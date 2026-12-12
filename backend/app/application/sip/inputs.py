"""Build the pure day input from a plan, quotes, and bars."""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from app.domain.costs.charges import charges
from app.domain.money import inr_to_paise, paise_to_inr
from app.domain.sip.carry import POOL
from app.domain.sip.state import DayInput, Leg, Rules, Tier, Vote


def rules_from(cfg: object, index_drop: Decimal | None) -> Rules:
    dip = cfg.dip_rules
    return Rules(
        min_drop_pct=Decimal(str(dip.min_drop_pct)),
        scope=dip.scope,
        max_premium_pct=Decimal(str(dip.max_premium_to_inav_pct)),
        tiers=tuple(
            Tier(Decimal(str(tier.drop)), Decimal(str(tier.deploy)), Decimal(str(tier.pull_forward)))
            for tier in dip.graded_tiers
        ),
        max_deploy_paise=None if dip.max_deploy_per_day_inr is None else inr_to_paise(dip.max_deploy_per_day_inr),
        max_carry_paise=None if dip.max_carry_inr is None else inr_to_paise(dip.max_carry_inr),
        force_last_n=dip.force_deploy_last_n_days,
        min_order_paise=inr_to_paise(dip.min_order_value_inr),
        fresh_sec=dip.require_fresh_quote_sec,
        min_quotes=dip.min_quotes,
        limit_offset_bps=cfg.execution.limit_offset_bps,
        tilt=Decimal(str(cfg.basket.rebalance_tilt)),
        tolerance=Decimal(str(cfg.basket.tolerance_band)),
        rollover=cfg.sip.rollover_unspent_month_end,
        index_drop_pct=index_drop,
        gate_min_prob=Decimal(str(cfg.ml.gate_min_prob)),
        gate_vote_rule=cfg.ml.gate_vote_rule,
    )


def reference_paise(kind: str, bars: list, sma_n: int, today: date) -> int | None:
    prior = [bar for bar in bars if bar.trading_date < today]
    if kind == "prev_close":
        return None if not prior else inr_to_paise(prior[-1].close)
    if kind == "open":
        today_bars = [bar for bar in bars if bar.trading_date == today]
        return None if not today_bars else inr_to_paise(today_bars[-1].open)
    if kind == "vwap":
        if not prior or prior[-1].volume <= 0:
            return None
        return inr_to_paise(prior[-1].traded_value / Decimal(prior[-1].volume))
    window = prior[-sma_n:]
    if len(window) < sma_n:
        return None
    average = sum((bar.close for bar in window), Decimal(0)) / Decimal(len(window))
    return inr_to_paise(average)


def month_figures(rows: list, year: int, month: int, timezone: str) -> tuple[int, int]:
    from zoneinfo import ZoneInfo

    zone = ZoneInfo(timezone)
    accrued = 0
    deployed = 0
    for row in rows:
        local = row.ts.astimezone(zone).date()
        if local.year != year or local.month != month:
            continue
        if row.type == "QUOTA_ACCRUAL":
            accrued += row.amount_paise
        elif row.type == "DEPLOYMENT":
            deployed += -row.amount_paise
        elif row.type == "REFUND_UNFILLED":
            deployed -= row.amount_paise
    return accrued, deployed


def premium_pct(ltp_paise: int | None, inav: Decimal | None) -> Decimal | None:
    if ltp_paise is None or inav is None or inav <= 0:
        return None
    return ((paise_to_inr(ltp_paise) - inav) / inav * Decimal(100)).quantize(Decimal("0.0001"))


def charge_for(side: str, value_paise: int, schedule_name: str):
    from app.domain.costs.schedule import schedule_for

    return charges(side, value_paise, schedule_for(schedule_name))


def empty_carry_key(scope: str, symbol: str) -> str:
    return symbol if scope == "per_etf" else POOL


async def build_day_input(
    container: object,
    plan,
    today: date,
    cfg,
    *,
    force: bool,
    manual_skip: bool,
    votes: tuple[Vote, ...] = (),
) -> DayInput:
    calendar = await container.calendar.snapshot()
    trading_days = calendar.trading_days_in_month(today.year, today.month)
    remaining = len([day for day in trading_days if day >= today])
    carry = await container.sip.carry_of(plan.id)
    accrued, deployed = month_figures(
        await container.sip.cash_for(plan.id), today.year, today.month, cfg.market.timezone
    )
    navs = await container.universe.latest_navs()
    etfs = {etf.symbol: etf for etf in await container.universe.list_etfs()}
    lots = await container.sip.list_lots()
    held: dict[str, int] = {}
    for lot in lots:
        if lot.remaining_qty <= 0:
            continue
        held[lot.symbol] = held.get(lot.symbol, 0) + lot.remaining_qty
    index_drop = await _index_drop(container, cfg, today)
    legs: list[Leg] = []
    now = container.clock.now_utc()
    for alloc in plan.allocations:
        quote = await _quote(container, alloc.symbol)
        bars = await container.universe.bars_for(alloc.symbol)
        ltp = None if quote is None else quote.price_paise
        age = None if quote is None else max(0, int((now - quote.as_of).total_seconds()))
        ref = reference_paise(cfg.dip_rules.reference_price, bars, cfg.dip_rules.sma_n, today)
        nav = navs.get(alloc.symbol)
        inav = None if nav is None else nav.inav
        listing = etfs.get(alloc.symbol)
        tradable = listing is not None and listing.status == "active"
        units = held.get(alloc.symbol, 0)
        holding = 0 if ltp is None else units * ltp
        legs.append(
            Leg(
                alloc.symbol,
                alloc.target_weight,
                alloc.min_weight,
                alloc.max_weight,
                ltp,
                age,
                ref,
                premium_pct(ltp, inav),
                holding,
                tradable,
            )
        )
    return DayInput(
        tuple(legs),
        tuple(sorted(carry.items())),
        plan.monthly_budget_paise,
        deployed,
        accrued,
        remaining,
        rules_from(cfg, index_drop),
        votes=votes,
        force=force,
        manual_skip=manual_skip,
    )


async def _quote(container: object, symbol: str):
    try:
        return await container.market.quote(symbol)
    except Exception:
        return None


async def _index_drop(container: object, cfg, today: date) -> Decimal | None:
    if cfg.dip_rules.scope != "index_proxy":
        return None
    points = await container.universe.index_points(cfg.screener.benchmark_index)
    prior = [point for point in points if point.trading_date < today and point.close is not None]
    current = [point for point in points if point.trading_date == today and point.close is not None]
    if not prior or not current:
        return None
    previous = prior[-1].close
    if previous <= 0:
        return None
    return ((previous - current[-1].close) / previous * Decimal(100)).quantize(Decimal("0.0001"))
