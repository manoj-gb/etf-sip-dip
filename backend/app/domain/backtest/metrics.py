"""Portfolio metrics. Rates are Decimal. Money stays in paise."""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from app.domain.ledger.xirr import xirr


def portfolio_xirr(flows: list[tuple[date, int]]) -> Decimal | None:
    return xirr(flows)


def max_drawdown(values: list[int]) -> Decimal:
    if not values:
        return Decimal(0)
    peak = values[0]
    worst = Decimal(0)
    for value in values:
        peak = max(peak, value)
        if peak > 0:
            worst = max(worst, Decimal(peak - value) / Decimal(peak))
    return worst


def total_return(final_paise: int, invested_paise: int) -> Decimal | None:
    if invested_paise <= 0:
        return None
    return Decimal(final_paise) / Decimal(invested_paise) - Decimal(1)


def cagr(final_paise: int, invested_paise: int, years: Decimal) -> Decimal | None:
    if invested_paise <= 0 or years <= 0 or final_paise <= 0:
        return None
    return (Decimal(final_paise) / Decimal(invested_paise)) ** (Decimal(1) / years) - Decimal(1)


def _mean(values: list[Decimal]) -> Decimal:
    return sum(values, Decimal(0)) / Decimal(len(values))


def _stdev(values: list[Decimal]) -> Decimal:
    if len(values) < 2:
        return Decimal(0)
    avg = _mean(values)
    var = sum((item - avg) ** 2 for item in values) / Decimal(len(values) - 1)
    return var.sqrt()


def daily_returns(values: list[int]) -> list[Decimal]:
    returns: list[Decimal] = []
    for previous, current in zip(values, values[1:], strict=False):
        if previous > 0:
            returns.append(Decimal(current - previous) / Decimal(previous))
    return returns


def volatility(returns: list[Decimal]) -> Decimal:
    return _stdev(returns) * Decimal(252).sqrt()


def sharpe(returns: list[Decimal]) -> Decimal:
    vol = _stdev(returns)
    if not returns or vol == 0:
        return Decimal(0)
    return _mean(returns) / vol * Decimal(252).sqrt()


def sortino(returns: list[Decimal]) -> Decimal:
    downside = [item for item in returns if item < 0]
    vol = _stdev(downside)
    if not returns or vol == 0:
        return Decimal(0)
    return _mean(returns) / vol * Decimal(252).sqrt()


def month_returns(equity: list[tuple[date, int]]) -> list[Decimal]:
    last: dict[tuple[int, int], int] = {}
    for day, value in equity:
        last[(day.year, day.month)] = value
    ordered = [last[key] for key in sorted(last)]
    returns: list[Decimal] = []
    for previous, current in zip(ordered, ordered[1:], strict=False):
        if previous > 0:
            returns.append(Decimal(current - previous) / Decimal(previous))
    return returns


def worst_month(month_returns: list[Decimal]) -> Decimal | None:
    if not month_returns:
        return None
    return min(month_returns)


def idle_cash_pct(carry_paise: list[int], invested_paise: list[int]) -> Decimal:
    if not carry_paise or not invested_paise:
        return Decimal(0)
    invested = _mean([Decimal(item) for item in invested_paise])
    if invested == 0:
        return Decimal(0)
    return _mean([Decimal(item) for item in carry_paise]) / invested


def average_cost(buys: list[tuple[int, int]]) -> Decimal | None:
    """Weighted purchase price in paise. Each buy is (qty, price_paise)."""
    qty = sum(units for units, _price in buys)
    if qty <= 0:
        return None
    spent = sum(units * price for units, price in buys)
    return Decimal(spent) / Decimal(qty)


def average_price(prices: list[int]) -> Decimal | None:
    if not prices:
        return None
    return _mean([Decimal(price) for price in prices])
