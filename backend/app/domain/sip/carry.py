"""Carry pool (one bucket) or one bucket per ETF."""

from __future__ import annotations

from decimal import Decimal

from app.domain.sip.allocation import split_by_weight
from app.domain.sip.state import Leg

POOL = ""


def mul_paise(amount: int, fraction: Decimal) -> int:
    if amount <= 0 or fraction <= 0:
        return 0
    from decimal import ROUND_DOWN

    return int((Decimal(amount) * fraction).to_integral_value(ROUND_DOWN))


def accrue(carry: dict[str, int], quota: int, legs: tuple[Leg, ...], per_etf: bool) -> None:
    if per_etf:
        shares = split_by_weight(quota, [(leg.symbol, leg.target_weight) for leg in legs])
        for symbol, share in shares.items():
            carry[symbol] = carry.get(symbol, 0) + share
        return
    carry[POOL] = carry.get(POOL, 0) + quota


def freeze(carry: dict[str, int]) -> tuple[tuple[str, int], ...]:
    return tuple(sorted(carry.items()))
