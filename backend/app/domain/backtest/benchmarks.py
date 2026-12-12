"""Plain SIP, fixed-day SIP, lump sum, and equal-weight hold. No dip rules."""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from app.domain.backtest.prices import Bar, by_day, decision_price
from app.domain.backtest.simulator import PathResult, Trade
from app.domain.costs.charges import charges
from app.domain.costs.schedule import CostSchedule
from app.domain.sip.allocation import split_by_weight


def _fee(amount: int, schedule: CostSchedule | None) -> int:
    if schedule is None or amount <= 0:
        return 0
    return charges("buy", amount, schedule).total_paise


def _deploy(
    today: date,
    book: dict[str, Bar],
    weights: tuple[tuple[str, Decimal], ...],
    cash: int,
    holdings: dict[str, int],
    proxy: str,
    blend: Decimal,
    schedule: CostSchedule | None,
) -> tuple[int, list[Trade], int]:
    prices = {
        symbol: decision_price(bar.open_paise, bar.close_paise, proxy, blend)
        for symbol, bar in ((symbol, book.get(symbol)) for symbol, _weight in weights)
        if bar is not None
    }
    shares = split_by_weight(cash, list(weights))
    trades: list[Trade] = []
    spent_fees = 0
    for symbol, budget in shares.items():
        price = prices.get(symbol)
        if price is None or price <= 0 or budget < price:
            continue
        qty = budget // price
        amount = qty * price
        fee = _fee(amount, schedule)
        while qty > 0 and amount + fee > budget:
            qty -= 1
            amount = qty * price
            fee = _fee(amount, schedule)
        if qty <= 0:
            continue
        holdings[symbol] = holdings.get(symbol, 0) + qty
        cash -= amount + fee
        spent_fees += fee
        trades.append(Trade(today, symbol, qty, price, amount, fee, "benchmark"))
    return cash, trades, spent_fees


def run_benchmark(
    kind: str,
    bars: list[Bar],
    weights: tuple[tuple[str, Decimal], ...],
    budget_paise: int,
    *,
    proxy: str,
    blend: Decimal,
    schedule: CostSchedule | None,
    fixed_day: int = 1,
) -> PathResult:
    days = by_day(bars)
    calendar = [day for day, _book in days]
    if kind == "equal_weight_hold":
        equal = Decimal(1) / Decimal(len(weights))
        weights = tuple((symbol, equal) for symbol, _weight in weights)
        contributions = {calendar[0]: budget_paise * _months(calendar)} if calendar else {}
    elif kind == "lump_sum":
        contributions = {calendar[0]: budget_paise * _months(calendar)} if calendar else {}
    elif kind == "fixed_day_sip":
        contributions = {day: budget_paise for day in _fixed_days(calendar, fixed_day)}
    elif kind == "daily_sip":
        contributions = _daily(calendar, budget_paise)
    else:
        raise ValueError(kind)
    return _finish(days, weights, contributions, proxy, blend, schedule)


def _months(calendar: list[date]) -> int:
    return len({(day.year, day.month) for day in calendar})


def _fixed_days(calendar: list[date], fixed_day: int) -> list[date]:
    chosen: list[date] = []
    seen: set[tuple[int, int]] = set()
    for day in calendar:
        key = (day.year, day.month)
        if key in seen:
            continue
        if day.day >= fixed_day:
            chosen.append(day)
            seen.add(key)
    return chosen


def _daily(calendar: list[date], budget_paise: int) -> dict[date, int]:
    by_month: dict[tuple[int, int], list[date]] = {}
    for day in calendar:
        by_month.setdefault((day.year, day.month), []).append(day)
    contributions: dict[date, int] = {}
    for month_days in by_month.values():
        quota = budget_paise // len(month_days)
        spare = budget_paise - quota * len(month_days)
        for index, day in enumerate(month_days):
            contributions[day] = quota + (spare if index == len(month_days) - 1 else 0)
    return contributions


def _finish(days, weights, contributions, proxy, blend, schedule) -> PathResult:
    holdings: dict[str, int] = {}
    cash = 0
    trades: list[Trade] = []
    equity: list[tuple[date, int]] = []
    flows: list[tuple[date, int]] = []
    charges_paid = 0
    buy_days = 0
    invested = 0
    invested_samples: list[int] = []
    carry_samples: list[int] = []
    for today, book in days:
        added = contributions.get(today, 0)
        cash += added
        invested += added
        if added:
            flows.append((today, -added))
        cash, bought, fees = _deploy(today, book, weights, cash, holdings, proxy, blend, schedule)
        charges_paid += fees
        trades.extend(bought)
        if bought:
            buy_days += 1
        mark = sum(
            holdings.get(symbol, 0) * book[symbol].close_paise
            for symbol, _weight in weights
            if symbol in book
        )
        equity.append((today, mark + cash))
        carry_samples.append(cash)
        invested_samples.append(invested)
    if equity:
        flows.append((equity[-1][0], equity[-1][1]))
    return PathResult(
        (),
        (),
        tuple(trades),
        tuple(equity),
        tuple(flows),
        buy_days,
        charges_paid,
        tuple(carry_samples),
        tuple(invested_samples),
    )
