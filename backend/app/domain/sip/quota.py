"""Daily quota from the budget still not accrued this month."""

from __future__ import annotations


def daily_quota(budget_paise: int, accrued_paise: int, remaining_days: int) -> int:
    if remaining_days <= 0:
        return 0
    left = budget_paise - accrued_paise
    if left <= 0:
        return 0
    return left // remaining_days
