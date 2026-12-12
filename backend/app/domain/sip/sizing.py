"""Whole-unit limit sizing. Cash that cannot buy one unit stays in carry."""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal


def limit_price(ltp_paise: int, offset_bps: int) -> int:
    bumped = Decimal(ltp_paise) * (Decimal(10000) + Decimal(offset_bps)) / Decimal(10000)
    return int(bumped.to_integral_value(ROUND_HALF_UP))


def size_leg(amount_paise: int, ltp_paise: int, offset_bps: int, min_order_paise: int) -> tuple[int, int, int]:
    limit = limit_price(ltp_paise, offset_bps)
    if limit <= 0 or amount_paise <= 0:
        return 0, limit, 0
    units = amount_paise // limit
    spend = units * limit
    if units < 1 or spend < min_order_paise:
        return 0, limit, 0
    return units, limit, spend
