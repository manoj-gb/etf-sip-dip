"""Run one backtest: dip-SIP through evaluate_day, plus the four benchmarks."""

from __future__ import annotations

from dataclasses import asdict
from datetime import date
from decimal import Decimal

from app.application.backtest.present import curve, heatmap, per_etf, stored_trade, summarise
from app.application.sip.inputs import rules_from
from app.domain.backtest.attribution import ladder
from app.domain.backtest.benchmarks import run_benchmark
from app.domain.backtest.gating import votes_for_day
from app.domain.backtest.metrics import daily_returns
from app.domain.backtest.prices import Bar, extend_bars, series_hash
from app.domain.backtest.simulator import PathResult, simulate
from app.domain.costs.schedule import schedule_for
from app.domain.money import inr_to_paise


class BacktestError(Exception):
    def __init__(self, code: str) -> None:
        self.code = code
        super().__init__(code)


def _snapshot_schedule(name: str) -> dict:
    schedule = schedule_for(name)
    return {key: str(value) if isinstance(value, Decimal) else value for key, value in asdict(schedule).items()}


def _weights(etfs: list[dict]) -> tuple[tuple[str, Decimal], ...]:
    parsed = tuple((item["symbol"], Decimal(str(item.get("weight") or 0))) for item in etfs)
    if not parsed:
        raise BacktestError("no_etfs")
    if all(weight == 0 for _symbol, weight in parsed):
        share = Decimal(1) / Decimal(len(parsed))
        return tuple((symbol, share) for symbol, _weight in parsed)
    return parsed


async def _load(universe, symbol: str, start: date, end: date) -> list[Bar]:
    rows = await universe.bars_for(symbol)
    bars = []
    for row in rows:
        if start <= row.trading_date <= end:
            bars.append(
                Bar(
                    row.trading_date,
                    symbol,
                    inr_to_paise(row.open),
                    inr_to_paise(row.close),
                    volume=row.volume,
                    traded_value_paise=inr_to_paise(row.traded_value),
                )
            )
    return bars


async def _index(universe, name: str) -> list[tuple[date, int]]:
    points = await universe.index_points(name)
    closes = []
    for point in points:
        if point.close is None:
            continue
        closes.append((point.trading_date, inr_to_paise(point.close)))
    return closes


def _align(series: dict[str, list[Bar]], start: date, end: date, index: list[tuple[date, int]], enabled: bool):
    if not series:
        raise BacktestError("no_prices")
    prepared: dict[str, list[Bar]] = {}
    flagged = False
    truncated = False
    for symbol, rows in series.items():
        if not rows:
            raise BacktestError("no_prices")
        extended, used = extend_bars(rows, index, start, enabled)
        flagged = flagged or used
        prepared[symbol] = extended
        if extended[0].day > start or extended[-1].day < end:
            truncated = True
    common = set.intersection(*({bar.day for bar in rows} for rows in prepared.values()))
    if not common:
        raise BacktestError("no_overlap")
    bars = [bar for rows in prepared.values() for bar in rows if bar.day in common]
    return bars, truncated, flagged


def _dip_rules(cfg, overrides: dict | None):
    dip = cfg.dip_rules
    if overrides:
        dip = dip.model_copy(update=overrides)
    return dip


def _rules(cfg, overrides: dict | None):
    return rules_from(cfg.model_copy(update={"dip_rules": _dip_rules(cfg, overrides)}), None)


def _excess(left: PathResult, right: PathResult) -> list[Decimal]:
    left_values = dict(left.equity_paise)
    right_values = dict(right.equity_paise)
    days = sorted(set(left_values) & set(right_values))
    left_returns = daily_returns([left_values[day] for day in days])
    right_returns = daily_returns([right_values[day] for day in days])
    return [one - other for one, other in zip(left_returns, right_returns, strict=False)]


def _xirr(path: PathResult) -> Decimal | None:
    from app.domain.backtest.metrics import portfolio_xirr

    return portfolio_xirr(list(path.cashflows))


async def execute_run(container, run_id: int) -> None:
    repo = container.backtest
    run = await repo.get_run(run_id)
    if run is None:
        return
    cfg = await container.config.effective()
    version = await container.config.version_id() or None
    try:
        await repo.update_run(run_id, status="running", progress=Decimal("0.1"))
        snapshot = run["config_snapshot"]
        start = date.fromisoformat(snapshot["dates"]["from"])
        end = date.fromisoformat(snapshot["dates"]["to"])
        weights = _weights(snapshot["etfs"])
        index_name = snapshot["attribution_reference"]
        index = await _index(container.universe, index_name)
        series = {symbol: await _load(container.universe, symbol, start, end) for symbol, _weight in weights}
        enabled = bool(snapshot["index_proxy"]["enabled"])
        bars, truncated, flagged = _align(series, start, end, index, enabled)
        proxy = snapshot["decision_price_proxy"]
        fallback = proxy == "intraday" and all(bar.intraday_paise is None for bar in bars)
        window = {
            "start": min(bar.day for bar in bars).isoformat(),
            "end": max(bar.day for bar in bars).isoformat(),
            "truncated": truncated,
            "data_hash": series_hash(bars),
            "index_proxy": {"enabled": enabled, "symbol": index_name, "flagged": flagged},
            "decision_price_proxy": "close_of_day" if fallback else proxy,
            "intraday_fallback": fallback,
        }
        await repo.update_run(run_id, data_window=window, progress=Decimal("0.3"))
        dip_rules = _dip_rules(cfg, snapshot.get("dip_overrides"))
        rules = _rules(cfg, snapshot.get("dip_overrides"))
        blend = Decimal(str(cfg.backtest.open_close_blend))
        slippage = cfg.paper.slippage_bps
        common = {"proxy": proxy, "blend": blend, "schedule": None}
        budget = inr_to_paise(snapshot["budget_inr"])
        try:
            schedule = schedule_for(snapshot["cost_schedule_id"])
        except KeyError as exc:
            raise BacktestError("unknown_schedule") from exc
        common["schedule"] = schedule
        dip = simulate(
            bars,
            weights,
            rules,
            budget,
            slippage_bps=slippage,
            reference_kind=dip_rules.reference_price,
            sma_n=dip_rules.sma_n,
            **common,
        )
        paths = {"dip_sip": dip}
        model = snapshot.get("include_ml_gating_model")
        if model:
            rows = container.ml.list_predictions(model=model)
            days = {bar.day for bar in bars}
            votes = {day: votes_for_day(day, rows, model) for day in days}
            paths["ml_gated"] = simulate(
                bars,
                weights,
                rules,
                budget,
                slippage_bps=slippage,
                reference_kind=dip_rules.reference_price,
                sma_n=dip_rules.sma_n,
                votes_by_day=votes,
                **common,
            )
        for kind in ("daily_sip", "fixed_day_sip", "lump_sum", "equal_weight_hold"):
            paths[kind] = run_benchmark(kind, bars, weights, budget, fixed_day=cfg.backtest.fixed_sip_day, **common)
        kinds = list(snapshot.get("strategies") or paths)
        if model and "ml_gated" not in kinds:
            kinds.append("ml_gated")
        ref_bars = [
            Bar(day, index_name, price, price)
            for day, price in index
            if window["start"] <= day.isoformat() <= window["end"]
        ]
        reference = None
        if ref_bars:
            reference = run_benchmark(
                "daily_sip",
                ref_bars,
                ((index_name, Decimal(1)),),
                inr_to_paise(snapshot["budget_inr"]),
                fixed_day=cfg.backtest.fixed_sip_day,
                **common,
            )
        small_symbols = snapshot.get("smallmid_etfs") or []
        small_weights = tuple((symbol, Decimal(1) / Decimal(len(small_symbols))) for symbol in small_symbols)
        small = paths["daily_sip"]
        if small_symbols:
            small_series = {symbol: await _load(container.universe, symbol, start, end) for symbol in small_symbols}
            small_bars, _truncated, _flagged = _align(small_series, start, end, index, False)
            small = run_benchmark(
                "daily_sip",
                small_bars,
                small_weights,
                inr_to_paise(snapshot["budget_inr"]),
                fixed_day=cfg.backtest.fixed_sip_day,
                **common,
            )
        named = [
            ("reference", None if reference is None else _xirr(reference)),
            ("low_cost_etf", _xirr(paths["daily_sip"])),
            ("smallmid_tilt", _xirr(small)),
            ("dip_timing", _xirr(dip)),
        ]
        excess = _excess(dip, small)
        steps = ladder(
            named,
            excess,
            block=cfg.backtest.bootstrap_block_days,
            samples=cfg.backtest.bootstrap_samples,
            seed=int(snapshot["seed"]),
        )
        closes = [bar.close_paise for bar in bars]
        days = sorted({bar.day for bar in bars})
        results = []
        trades = []
        for kind in kinds:
            if kind not in paths:
                continue
            path = paths[kind]
            metrics = summarise(path, closes)
            buy_map = heatmap(days, path)
            metrics["heatmap"] = buy_map
            results.append(
                {
                    "strategy": kind,
                    "metrics": metrics,
                    "equity_curve": curve(path),
                    "cashflows": [{"date": day.isoformat(), "amount_inr": amount} for day, amount in _flows(path)],
                    "per_etf": per_etf(path),
                    "heatmap": buy_map,
                }
            )
            trades.extend(stored_trade(kind, trade) for trade in path.trades)
        attribution = [
            {
                "step": step.name,
                "xirr": None if step.xirr is None else float(step.xirr),
                "increment": None if step.increment is None else float(step.increment),
                "ci_low": None if step.ci_low is None else float(step.ci_low),
                "ci_high": None if step.ci_high is None else float(step.ci_high),
            }
            for step in steps
        ]
        await repo.finish_run(run_id, results, trades, attribution)
        await container.audit.write(
            actor="system",
            event_type="backtest.completed",
            entity_type="backtest_run",
            entity_id=str(run_id),
            payload={"data_hash": window["data_hash"], "seed": snapshot["seed"]},
            config_version=version,
        )
    except BacktestError as exc:
        await _fail(container, run_id, exc.code, version)
    except Exception:
        await _fail(container, run_id, "failed", version)
        raise


def _flows(path: PathResult) -> list[tuple[date, float]]:
    from app.application.backtest.present import money

    return [(day, money(amount)) for day, amount in path.cashflows]


async def _fail(container, run_id: int, code: str, version) -> None:
    await container.backtest.update_run(run_id, status="failed", error=code, progress=Decimal(1))
    await container.audit.write(
        actor="system",
        event_type="backtest.failed",
        entity_type="backtest_run",
        entity_id=str(run_id),
        payload={"error": code},
        config_version=version,
    )
