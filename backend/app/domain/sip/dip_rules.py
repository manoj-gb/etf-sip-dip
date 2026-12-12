"""Which ETFs can be bought today, and whether gating models block the buy."""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal

from app.domain.sip.state import Leg, Reason, Rules, Tier, Vote


def drop_pct(reference_paise: int, ltp_paise: int) -> Decimal:
    value = (Decimal(reference_paise) - Decimal(ltp_paise)) / Decimal(reference_paise) * Decimal(100)
    return value.quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)


def matching_tier(drop: Decimal, tiers: tuple[Tier, ...]) -> Tier | None:
    found: Tier | None = None
    for tier in sorted(tiers, key=lambda item: item.drop):
        if drop >= tier.drop:
            found = tier
    return found


def usable_legs(legs: tuple[Leg, ...], rules: Rules) -> tuple[list[Leg], list[Reason]]:
    usable: list[Leg] = []
    reasons: list[Reason] = []
    for leg in legs:
        if not leg.tradable:
            reasons.append(Reason("SUSPENDED", f"{leg.symbol} is suspended or delisted", leg.symbol))
            continue
        fresh = (
            leg.ltp_paise is not None
            and leg.quote_age_sec is not None
            and leg.quote_age_sec <= rules.fresh_sec
            and leg.reference_paise is not None
            and leg.reference_paise > 0
        )
        if not fresh:
            reasons.append(Reason("NO_FRESH_QUOTE", f"{leg.symbol} has no fresh quote", leg.symbol))
            continue
        if leg.premium_pct is not None and leg.premium_pct > rules.max_premium_pct:
            reasons.append(Reason("PREMIUM_TOO_HIGH", f"{leg.symbol} premium is above the cap", leg.symbol))
            continue
        usable.append(leg)
    return usable, reasons


def model_blocks(votes: tuple[Vote, ...], rules: Rules) -> bool:
    gating = [vote for vote in votes if vote.mode == "gating"]
    if not gating:
        return False
    blocked = [vote for vote in gating if vote.probability < rules.gate_min_prob]
    count = len(blocked)
    total = len(gating)
    if rules.gate_vote_rule == "any":
        return count >= 1
    if rules.gate_vote_rule == "all":
        return count == total
    return count * 2 > total
