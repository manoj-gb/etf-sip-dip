"""The simulator's decisions are evaluate_day's decisions."""

from datetime import date
from decimal import Decimal

from app.domain.backtest.prices import Bar, decision_price, extend_bars
from app.domain.backtest.simulator import simulate
from app.domain.money import inr_to_paise
from app.domain.sip.evaluate_day import evaluate_day
from app.domain.sip.state import DayInput, Leg, Rules, Tier


def _rules() -> Rules:
    return Rules(
        Decimal("0"),
        "per_etf",
        Decimal("0.5"),
        (Tier(Decimal("0"), Decimal("1"), Decimal("0")),),
        None,
        None,
        0,
        inr_to_paise(1),
        120,
        1,
        0,
        Decimal("0.5"),
        Decimal("0.05"),
        False,
        None,
        Decimal("0.45"),
        "majority",
    )


def _bars() -> list[Bar]:
    closes = [100, 101, 90]
    rows = []
    for day, close in zip((2, 3, 4), closes, strict=True):
        price = inr_to_paise(close)
        rows.append(Bar(date(2024, 1, day), "A", price, price))
    return rows


def test_decisions_match_evaluate_day() -> None:
    bars = _bars()
    rules = _rules()
    budget = inr_to_paise(10000)
    weights = (("A", Decimal(1)),)
    sim = simulate(
        bars,
        weights,
        rules,
        budget,
        proxy="close_of_day",
        blend=Decimal("0.5"),
        slippage_bps=0,
        schedule=None,
    )
    carry: tuple = ()
    accrued = 0
    deployed = 0
    holdings = 0
    month = None
    verdicts = []
    qtys = []
    calendar = [bar.day for bar in bars]
    previous = None
    for bar in bars:
        if month != (bar.day.year, bar.day.month):
            accrued = 0
            deployed = 0
            month = (bar.day.year, bar.day.month)
        price = bar.close_paise
        remaining = sum(
            1
            for day in calendar
            if day.year == bar.day.year and day.month == bar.day.month and day >= bar.day
        )
        result = evaluate_day(
            DayInput(
                (
                    Leg(
                        "A",
                        Decimal(1),
                        Decimal(0),
                        Decimal(1),
                        price,
                        0,
                        previous,
                        None,
                        holdings * price,
                        True,
                    ),
                ),
                carry,
                budget,
                deployed,
                accrued,
                remaining,
                rules,
            )
        )
        verdicts.append(result.verdict)
        qtys.append(tuple((order.symbol, order.qty) for order in result.orders))
        carry = result.carry_after
        accrued = result.accrued_paise
        deployed += result.spent_paise
        holdings += sum(order.qty for order in result.orders)
        previous = price
    assert sim.verdicts == tuple(verdicts)
    assert tuple(tuple((order.symbol, order.qty) for order in day) for day in sim.orders) == tuple(qtys)


def test_blend_proxy_is_between_open_and_close() -> None:
    assert decision_price(100, 200, "open_close_blend", Decimal("0.5")) == 150
    assert decision_price(100, 200, "close_of_day", Decimal("0.5")) == 200


def test_index_proxy_is_off_unless_enabled() -> None:
    bars = [Bar(date(2024, 6, 3), "A", 100, 100)]
    index = [(date(2024, 6, 1), 50), (date(2024, 6, 3), 100)]
    plain, flagged = extend_bars(bars, index, date(2024, 6, 1), False)
    assert plain == bars
    assert flagged is False
    extended, used = extend_bars(bars, index, date(2024, 6, 1), True)
    assert used is True
    assert extended[0].day == date(2024, 6, 1)
    assert extended[-1] == bars[0]
