"""Rolling SIP XIRR. One contribution on the last session of each month."""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from app.domain.backtest.metrics import portfolio_xirr


def _add_years(day: date, years: int) -> date:
    try:
        return day.replace(year=day.year + years)
    except ValueError:
        return day.replace(year=day.year + years, day=28)


def _month_ends(closes: list[tuple[date, int]]) -> list[tuple[date, int]]:
    ends: dict[tuple[int, int], tuple[date, int]] = {}
    for day, price in closes:
        ends[(day.year, day.month)] = (day, price)
    return [ends[key] for key in sorted(ends)]


def rolling_sip_xirr(
    closes: list[tuple[date, int]],
    *,
    window_years: int,
    monthly_paise: int,
) -> tuple[Decimal, Decimal, Decimal] | None:
    ends = _month_ends(closes)
    rates: list[Decimal] = []
    for index, (start, _price) in enumerate(ends):
        horizon = _add_years(start, window_years)
        window = [(day, price) for day, price in ends[index:] if day <= horizon]
        if not window or window[-1][0] < horizon:
            continue
        flows: list[tuple[date, int]] = [(day, -monthly_paise) for day, _price in window]
        qty = 0
        for _day, price in window:
            if price > 0:
                qty += monthly_paise // price
        terminal = qty * window[-1][1]
        flows.append((window[-1][0], terminal))
        rate = portfolio_xirr(flows)
        if rate is not None:
            rates.append(rate)
    if not rates:
        return None
    rates.sort()
    mid = rates[len(rates) // 2]
    return rates[0], mid, rates[-1]
