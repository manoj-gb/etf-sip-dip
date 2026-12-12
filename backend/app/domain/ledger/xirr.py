"""Annual XIRR by bisection. Money stays in paise; the rate is a Decimal."""

from __future__ import annotations

from datetime import date
from decimal import Decimal


def xirr(flows: list[tuple[date, int]]) -> Decimal | None:
    if len(flows) < 2:
        return None
    if not any(amount > 0 for _day, amount in flows) or not any(amount < 0 for _day, amount in flows):
        return None
    start = min(day for day, _amount in flows)

    def npv(rate: Decimal) -> Decimal:
        total = Decimal(0)
        for day, amount in flows:
            years = Decimal((day - start).days) / Decimal(365)
            total += Decimal(amount) / (Decimal(1) + rate) ** years
        return total

    low = Decimal("-0.9")
    high = Decimal("10")
    low_value = npv(low)
    high_value = npv(high)
    if low_value == 0:
        return low
    if high_value == 0:
        return high
    if low_value * high_value > 0:
        return None
    for _ in range(80):
        mid = (low + high) / 2
        value = npv(mid)
        if value == 0:
            return mid
        if value > 0:
            low = mid
        else:
            high = mid
    return (low + high) / 2
