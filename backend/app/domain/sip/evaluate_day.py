"""One trading day's verdict. Pure: the same input always returns the same result."""

from __future__ import annotations

from decimal import Decimal

from app.domain.sip.allocation import effective_weights, split_by_weight
from app.domain.sip.carry import POOL, accrue, freeze, mul_paise
from app.domain.sip.dip_rules import drop_pct, matching_tier, model_blocks, usable_legs
from app.domain.sip.quota import daily_quota
from app.domain.sip.sizing import size_leg
from app.domain.sip.state import (
    DayInput,
    DayResult,
    Leg,
    LegView,
    OrderIntent,
    Reason,
    Rules,
)


def _cap(pool_draw: int, pull_draw: int, headroom: int) -> tuple[int, int]:
    if pool_draw + pull_draw <= headroom:
        return pool_draw, pull_draw
    pull_draw = min(pull_draw, max(headroom, 0))
    pool_draw = min(pool_draw, max(headroom - pull_draw, 0))
    return pool_draw, pull_draw


def _headroom(inp: DayInput) -> int:
    room = max(0, inp.budget_paise - inp.deployed_paise)
    if inp.rules.max_deploy_paise is not None:
        room = min(room, inp.rules.max_deploy_paise)
    return room


def _basket_drop(legs: list[Leg]) -> Decimal:
    weight = sum((leg.target_weight for leg in legs), Decimal(0))
    if weight == 0:
        return Decimal(0)
    total = Decimal(0)
    for leg in legs:
        assert leg.reference_paise is not None and leg.ltp_paise is not None
        total += drop_pct(leg.reference_paise, leg.ltp_paise) * leg.target_weight
    return total / weight


def _view(
    leg: Leg,
    drop: Decimal | None,
    amount: int,
    units: int,
    limit: int | None,
) -> LegView:
    return LegView(
        leg.symbol,
        leg.ltp_paise,
        leg.reference_paise,
        drop,
        leg.premium_pct,
        amount,
        units,
        limit,
    )


def _finish(
    inp: DayInput,
    verdict: str,
    reasons: list[Reason],
    carry: dict[str, int],
    accrued: int,
    quota: int,
    pull: int,
    spent: int,
    views: list[LegView],
    orders: list[OrderIntent],
) -> DayResult:
    return DayResult(
        verdict,
        tuple(reasons),
        tuple(views),
        tuple(orders),
        inp.carry,
        freeze(carry),
        quota,
        pull,
        spent,
        accrued,
    )


def _fraction(drop: Decimal | None, rules: Rules, forced: bool) -> tuple[bool, Decimal, Decimal]:
    if forced:
        return True, Decimal(1), Decimal(0)
    if drop is None or drop < rules.min_drop_pct:
        return False, Decimal(0), Decimal(0)
    tier = matching_tier(drop, rules.tiers)
    if tier is None or tier.deploy <= 0:
        return False, Decimal(0), Decimal(0)
    return True, tier.deploy, tier.pull_forward


def evaluate_day(inp: DayInput) -> DayResult:
    rules = inp.rules
    carry = dict(inp.carry)
    per_etf = rules.scope == "per_etf"
    quota = daily_quota(inp.budget_paise, inp.accrued_paise, inp.remaining_days)
    accrue(carry, quota, inp.legs, per_etf)
    accrued = inp.accrued_paise + quota
    reasons: list[Reason] = []

    if inp.manual_skip:
        reasons.append(Reason("MANUAL_SKIP", "the operator skipped today", None))
        views = [_view(leg, None, 0, 0, None) for leg in inp.legs]
        return _finish(inp, "SKIP", reasons, carry, accrued, quota, 0, 0, views, [])

    usable, data_reasons = usable_legs(inp.legs, rules)
    reasons.extend(data_reasons)
    if rules.scope == "index_proxy" and rules.index_drop_pct is None:
        reasons.append(Reason("NO_INDEX", "the index move is unavailable", None))
        views = [_view(leg, None, 0, 0, None) for leg in inp.legs]
        return _finish(inp, "SKIP_DATA", reasons, carry, accrued, quota, 0, 0, views, [])
    if len(usable) < rules.min_quotes:
        reasons.append(Reason("SKIP_DATA", "not enough fresh quotes", None))
        views = [_view(leg, None, 0, 0, None) for leg in inp.legs]
        return _finish(inp, "SKIP_DATA", reasons, carry, accrued, quota, 0, 0, views, [])

    forced = inp.force or (inp.remaining_days <= rules.force_last_n and not rules.rollover)
    if forced:
        reasons.append(Reason("FORCED", "month-end deployment", None))
    blocked = (not forced) and model_blocks(inp.votes, rules)
    headroom = _headroom(inp)
    unaccrued = max(0, inp.budget_paise - accrued)
    orders: list[OrderIntent] = []
    views: list[LegView] = []
    spent = 0
    pull_used = 0
    qualified = False

    if per_etf:
        future = split_by_weight(unaccrued, [(leg.symbol, leg.target_weight) for leg in inp.legs])
        usable_symbols = {leg.symbol for leg in usable}
        planned: dict[str, tuple[int, int, Decimal | None]] = {}
        for leg in inp.legs:
            drop = None
            fraction = Decimal(0)
            pull = Decimal(0)
            if leg.symbol in usable_symbols:
                assert leg.reference_paise is not None and leg.ltp_paise is not None
                drop = drop_pct(leg.reference_paise, leg.ltp_paise)
                ok, fraction, pull = _fraction(drop, rules, forced)
                qualified = qualified or ok
                if blocked:
                    fraction = Decimal(0)
                    pull = Decimal(0)
            bucket = carry.get(leg.symbol, 0)
            from_bucket = mul_paise(bucket, fraction)
            extra = mul_paise(future.get(leg.symbol, 0), pull)
            planned[leg.symbol] = (from_bucket + extra, from_bucket, drop)
        _apply_carry_cap(carry, planned, rules, usable_symbols, reasons, per_etf=True)
        clipped = _clip_plan(planned, headroom)
        for leg in inp.legs:
            amount, from_bucket, drop = clipped[leg.symbol]
            units, limit, leg_spend, from_carry, leg_pull = _buy(leg, amount, from_bucket, rules, reasons)
            if units > 0:
                orders.append(OrderIntent(leg.symbol, units, limit, leg_spend, from_carry, leg_pull))
            bucket = carry.get(leg.symbol, 0)
            carry[leg.symbol] = bucket - from_carry
            spent += leg_spend
            pull_used += leg_pull
            views.append(_view(leg, drop, leg_spend, units, limit if leg.symbol in usable_symbols else None))
    else:
        market_drop = rules.index_drop_pct if rules.scope == "index_proxy" else _basket_drop(usable)
        ok, fraction, pull = _fraction(market_drop, rules, forced)
        qualified = ok
        if blocked:
            fraction = Decimal(0)
            pull = Decimal(0)
        total_weight = sum((leg.target_weight for leg in inp.legs), Decimal(0)) or Decimal(1)
        usable_weight = sum((leg.target_weight for leg in usable), Decimal(0))
        scale = usable_weight / total_weight
        pool = carry.get(POOL, 0)
        pool_draw = mul_paise(pool, fraction * scale)
        pull_draw = mul_paise(unaccrued, pull * scale)
        if rules.max_carry_paise is not None and pool > rules.max_carry_paise:
            reasons.append(Reason("MAX_CARRY", "carry is above the cap", None))
            excess = mul_paise(pool - rules.max_carry_paise, scale)
            if pool_draw < excess:
                pool_draw = excess
        pool_draw, pull_draw = _cap(pool_draw, pull_draw, headroom)
        shares = split_by_weight(pool_draw + pull_draw, effective_weights(usable, rules.tilt, rules.tolerance))
        taken_budget = pool_draw
        for leg in inp.legs:
            drop = None
            if leg in usable:
                assert leg.reference_paise is not None and leg.ltp_paise is not None
                drop = drop_pct(leg.reference_paise, leg.ltp_paise)
            amount = shares.get(leg.symbol, 0)
            from_bucket = min(amount, taken_budget)
            taken_budget -= from_bucket
            units, limit, leg_spend, from_carry, leg_pull = _buy(leg, amount, from_bucket, rules, reasons)
            if units > 0:
                orders.append(OrderIntent(leg.symbol, units, limit, leg_spend, from_carry, leg_pull))
            spent += leg_spend
            pull_used += leg_pull
            views.append(_view(leg, drop, leg_spend, units, limit if leg in usable else None))
        carry[POOL] = pool - sum(order.from_carry_paise for order in orders)

    accrued_after = accrued + pull_used
    if orders and forced:
        verdict = "FORCED_BUY"
    elif orders:
        verdict = "BUY"
    elif blocked and qualified:
        verdict = "BLOCKED"
    else:
        verdict = "SKIP"
    return _finish(inp, verdict, reasons, carry, accrued_after, quota, pull_used, spent, views, orders)


def _buy(
    leg: Leg,
    amount: int,
    from_bucket: int,
    rules: Rules,
    reasons: list[Reason],
) -> tuple[int, int, int, int, int]:
    if amount <= 0 or leg.ltp_paise is None:
        return 0, 0, 0, 0, 0
    units, limit, spend = size_leg(amount, leg.ltp_paise, rules.limit_offset_bps, rules.min_order_paise)
    if units == 0:
        reasons.append(Reason("MIN_ORDER_VALUE", f"{leg.symbol} is below the minimum order", leg.symbol))
        return 0, limit, 0, 0, 0
    from_carry = min(spend, from_bucket)
    return units, limit, spend, from_carry, spend - from_carry


def _apply_carry_cap(
    carry: dict[str, int],
    planned: dict[str, tuple[int, int, Decimal | None]],
    rules: Rules,
    usable_symbols: set[str],
    reasons: list[Reason],
    *,
    per_etf: bool,
) -> None:
    if rules.max_carry_paise is None or not per_etf:
        return
    total = sum(carry.get(leg_symbol, 0) for leg_symbol in planned)
    if total <= rules.max_carry_paise:
        return
    reasons.append(Reason("MAX_CARRY", "carry is above the cap", None))
    already = sum(item[0] for item in planned.values())
    excess = total - rules.max_carry_paise
    if already >= excess:
        return
    weights = [(symbol, Decimal(carry.get(symbol, 0))) for symbol in usable_symbols]
    extra = split_by_weight(excess - already, weights)
    for symbol, share in extra.items():
        amount, from_bucket, drop = planned[symbol]
        bucket = carry.get(symbol, 0)
        planned[symbol] = (amount + share, min(bucket, from_bucket + share), drop)


def _clip_plan(
    planned: dict[str, tuple[int, int, Decimal | None]],
    headroom: int,
) -> dict[str, tuple[int, int, Decimal | None]]:
    total = sum(item[0] for item in planned.values())
    if total <= headroom:
        return planned
    amounts = split_by_weight(headroom, [(symbol, Decimal(item[0])) for symbol, item in planned.items()])
    clipped: dict[str, tuple[int, int, Decimal | None]] = {}
    for symbol, (amount, from_bucket, drop) in planned.items():
        allowed = amounts.get(symbol, 0)
        clipped[symbol] = (allowed, min(from_bucket, allowed), drop)
    return clipped
