"""Parameter sweep with a time split. Each cell records in-sample and out-of-sample XIRR."""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from app.application.backtest.run_backtest import (
    BacktestError,
    _align,
    _dip_rules,
    _index,
    _load,
    _rules,
    _weights,
    _xirr,
)
from app.domain.backtest.simulator import simulate
from app.domain.backtest.sweep import degradation_pp, degraded, grid_cells, split_dates
from app.domain.costs.schedule import schedule_for
from app.domain.money import inr_to_paise


async def execute_sweep(container, sweep_id: int) -> None:
    repo = container.backtest
    sweep = await repo.get_sweep(sweep_id)
    if sweep is None:
        return
    cfg = await container.config.effective()
    version = await container.config.version_id() or None
    base = sweep["base_run_config"]
    try:
        await repo.finish_sweep(sweep_id, [], status="running")
        start = date.fromisoformat(base["dates"]["from"])
        end = date.fromisoformat(base["dates"]["to"])
        weights = _weights(base["etfs"])
        index_name = base["attribution_reference"]
        index = await _index(container.universe, index_name)
        series = {symbol: await _load(container.universe, symbol, start, end) for symbol, _weight in weights}
        bars, _truncated, _flagged = _align(series, start, end, index, bool(base["index_proxy"]["enabled"]))
        days = sorted({bar.day for bar in bars})
        train, test = split_dates(days, Decimal(str(sweep["split"].get("train_fraction", "0.7"))))
        train_set, test_set = set(train), set(test)
        train_bars = [bar for bar in bars if bar.day in train_set]
        test_bars = [bar for bar in bars if bar.day in test_set]
        schedule = schedule_for(base["cost_schedule_id"])
        common = {
            "proxy": base["decision_price_proxy"],
            "blend": Decimal(str(cfg.backtest.open_close_blend)),
            "schedule": schedule,
        }
        budget = inr_to_paise(base["budget_inr"])
        threshold = Decimal(str(cfg.backtest.degradation_warn_pp))
        cells = []
        for params in grid_cells(sweep["grid"]):
            try:
                overrides = {**(base.get("dip_overrides") or {}), **params}
                dip_rules = _dip_rules(cfg, overrides)
                rules = _rules(cfg, overrides)
                in_path = simulate(
                    train_bars,
                    weights,
                    rules,
                    budget,
                    slippage_bps=cfg.paper.slippage_bps,
                    reference_kind=dip_rules.reference_price,
                    sma_n=dip_rules.sma_n,
                    **common,
                )
                out_path = simulate(
                    test_bars,
                    weights,
                    rules,
                    budget,
                    slippage_bps=cfg.paper.slippage_bps,
                    reference_kind=dip_rules.reference_price,
                    sma_n=dip_rules.sma_n,
                    prior_bars=train_bars,
                    **common,
                )
                in_rate = _xirr(in_path)
                out_rate = _xirr(out_path)
                gap = degradation_pp(in_rate, out_rate)
                cells.append(
                    {
                        "params": params,
                        "status": "done",
                        "error": None,
                        "in_sample": {"xirr": None if in_rate is None else float(in_rate)},
                        "out_of_sample": {"xirr": None if out_rate is None else float(out_rate)},
                        "degradation": None if gap is None else float(gap),
                        "warning": degraded(gap, threshold),
                    }
                )
            except Exception as exc:
                cells.append(
                    {
                        "params": params,
                        "status": "failed",
                        "error": type(exc).__name__,
                        "in_sample": {"xirr": None},
                        "out_of_sample": {"xirr": None},
                        "degradation": None,
                        "warning": False,
                    }
                )
        ranked = sorted(
            cells,
            key=lambda cell: cell["in_sample"]["xirr"] if cell["in_sample"]["xirr"] is not None else -(10**9),
            reverse=True,
        )
        for rank, cell in enumerate(ranked, start=1):
            cell["rank_in_sample"] = rank if cell["status"] == "done" else None
        await repo.finish_sweep(sweep_id, ranked, status="done")
        await repo.update_sweep_split(sweep_id, {"train_end": train[-1].isoformat() if train else None})
        best = next((cell for cell in ranked if cell["status"] == "done"), None)
        await container.audit.write(
            actor="system",
            event_type="backtest.sweep_completed",
            entity_type="sweep",
            entity_id=str(sweep_id),
            payload={"cells": len(ranked), "warning": bool(best and best["warning"])},
            config_version=version,
        )
    except (BacktestError, Exception) as exc:
        code = exc.code if isinstance(exc, BacktestError) else "failed"
        await repo.finish_sweep(sweep_id, [], status="failed")
        await container.audit.write(
            actor="system",
            event_type="backtest.sweep_failed",
            entity_type="sweep",
            entity_id=str(sweep_id),
            payload={"error": code},
            config_version=version,
        )
        if not isinstance(exc, BacktestError):
            raise
