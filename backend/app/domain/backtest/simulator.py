"""Replay trading days through the shared evaluate_day rules."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from app.domain.backtest.prices import Bar, by_day, decision_price
from app.domain.backtest.prices import reference_paise as leg_reference_paise
from app.domain.costs.charges import charges
from app.domain.costs.schedule import CostSchedule
from app.domain.sip.carry import POOL, freeze
from app.domain.sip.evaluate_day import evaluate_day
from app.domain.sip.sizing import limit_price
from app.domain.sip.state import DayInput, Leg, OrderIntent, Rules, Vote


@dataclass(frozen=True)
class Trade:
    day: date
    symbol: str
    qty: int
    price_paise: int
    amount_paise: int
    charges_paise: int
    reason: str


@dataclass(frozen=True)
class PathResult:
    verdicts: tuple[str, ...]
    orders: tuple[tuple[OrderIntent, ...], ...]
    trades: tuple[Trade, ...]
    equity_paise: tuple[tuple[date, int], ...]
    cashflows: tuple[tuple[date, int], ...]
    buy_days: int
    charges_paise: int
    carry_paise: tuple[int, ...]
    invested_paise: tuple[int, ...]


def _fill(quote: int, limit: int, slippage_bps: int) -> int | None:
    slipped = limit_price(quote, slippage_bps)
    if quote <= 0 or limit < slipped:
        return None
    return slipped


def _remaining(days: list[date], today: date) -> int:
    return sum(1 for day in days if day.year == today.year and day.month == today.month and day >= today)


def simulate(
    bars: list[Bar],
    weights: tuple[tuple[str, Decimal], ...],
    rules: Rules,
    budget_paise: int,
    *,
    proxy: str,
    blend: Decimal,
    slippage_bps: int,
    schedule: CostSchedule | None,
    reference_kind: str = "prev_close",
    sma_n: int = 20,
    min_weight: Decimal = Decimal(0),
    max_weight: Decimal = Decimal(1),
    votes_by_day: dict[date, tuple[Vote, ...]] | None = None,
    prior_bars: list[Bar] | None = None,
) -> PathResult:
    days = by_day(bars)
    calendar = [day for day, _bars in days]
    carry: tuple[tuple[str, int], ...] = ()
    accrued = 0
    deployed = 0
    month: tuple[int, int] | None = None
    holdings: dict[str, int] = {}
    cost: dict[str, int] = {}
    verdicts: list[str] = []
    orders: list[tuple[OrderIntent, ...]] = []
    trades: list[Trade] = []
    equity: list[tuple[date, int]] = []
    flows: list[tuple[date, int]] = []
    carry_samples: list[int] = []
    invested_samples: list[int] = []
    invested = 0
    charges_paid = 0
    buy_days = 0
    history: dict[str, list[Bar]] = {}
    if prior_bars:
        for _day, book in by_day(prior_bars):
            for symbol, bar in book.items():
                history.setdefault(symbol, []).append(bar)

    for today, book in days:
        if month != (today.year, today.month):
            accrued = 0
            deployed = 0
            month = (today.year, today.month)
        legs = []
        for symbol, weight in weights:
            bar = book.get(symbol)
            price = (
                None
                if bar is None
                else decision_price(bar.open_paise, bar.close_paise, proxy, blend, intraday_paise=bar.intraday_paise)
            )
            ref = None if bar is None else leg_reference_paise(reference_kind, history.get(symbol, ()), bar, sma_n)
            held = holdings.get(symbol, 0)
            legs.append(
                Leg(
                    symbol,
                    weight,
                    min_weight,
                    max_weight,
                    price,
                    0 if price is not None else None,
                    ref,
                    None,
                    0 if price is None else held * price,
                    True,
                )
            )
        result = evaluate_day(
            DayInput(
                tuple(legs),
                carry,
                budget_paise,
                deployed,
                accrued,
                _remaining(calendar, today),
                rules,
                () if votes_by_day is None else votes_by_day.get(today, ()),
            )
        )
        verdicts.append(result.verdict)
        orders.append(result.orders)
        if result.verdict in {"BUY", "FORCED_BUY"}:
            buy_days += 1
        carry_map = dict(result.carry_after)
        carry_key = POOL if rules.scope != "per_etf" else None
        filled_notional = 0
        for order in result.orders:
            quote = next(leg.ltp_paise for leg in legs if leg.symbol == order.symbol)
            assert quote is not None
            filled = _fill(quote, order.limit_price_paise, slippage_bps)
            key = carry_key if carry_key is not None else order.symbol
            if filled is None or order.qty <= 0:
                carry_map[key] = carry_map.get(key, 0) + order.spend_paise
            else:
                amount = order.qty * filled
                fee = 0 if schedule is None else charges("buy", amount, schedule).total_paise
                charges_paid += fee
                holdings[order.symbol] = holdings.get(order.symbol, 0) + order.qty
                cost[order.symbol] = cost.get(order.symbol, 0) + amount
                refund = order.spend_paise - amount - fee
                filled_notional += amount
                trades.append(Trade(today, order.symbol, order.qty, filled, amount, fee, result.verdict))
                if refund > 0:
                    carry_map[key] = carry_map.get(key, 0) + refund
        carry = freeze(carry_map)
        accrued = result.accrued_paise
        deployed += filled_notional
        invested += result.quota_paise
        idle = sum(amount for _key, amount in carry)
        mark = 0
        for symbol, _weight in weights:
            bar = book.get(symbol)
            if bar is not None:
                mark += holdings.get(symbol, 0) * bar.close_paise
                history.setdefault(symbol, []).append(bar)
        equity.append((today, mark + idle))
        flows.append((today, -result.quota_paise))
        carry_samples.append(max(idle, 0))
        invested_samples.append(invested)

    if equity:
        last_day, last_value = equity[-1]
        flows.append((last_day, last_value))
    return PathResult(
        tuple(verdicts),
        tuple(orders),
        tuple(trades),
        tuple(equity),
        tuple(flows),
        buy_days,
        charges_paid,
        tuple(carry_samples),
        tuple(invested_samples),
    )
