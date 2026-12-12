"""Benchmarks put the same rupees to work on different schedules."""

from datetime import date
from decimal import Decimal

from app.domain.backtest.benchmarks import run_benchmark
from app.domain.backtest.prices import Bar
from app.domain.money import inr_to_paise


def _bars() -> list[Bar]:
    rows = []
    for day, close in ((2, 100), (3, 100), (4, 110)):
        rows.append(Bar(date(2024, 1, day), "A", inr_to_paise(close), inr_to_paise(close)))
        rows.append(Bar(date(2024, 1, day), "B", inr_to_paise(close), inr_to_paise(close)))
    return rows


def test_daily_sip_buys_on_more_days_than_the_fixed_day() -> None:
    weights = (("A", Decimal("0.5")), ("B", Decimal("0.5")))
    budget = inr_to_paise(3000)
    daily = run_benchmark("daily_sip", _bars(), weights, budget, proxy="close_of_day", blend=Decimal(0), schedule=None)
    fixed = run_benchmark(
        "fixed_day_sip",
        _bars(),
        weights,
        budget,
        proxy="close_of_day",
        blend=Decimal(0),
        schedule=None,
        fixed_day=2,
    )
    assert daily.buy_days == 3
    assert fixed.buy_days == 1


def test_equal_weight_ignores_the_plan_weights() -> None:
    weights = (("A", Decimal("0.8")), ("B", Decimal("0.2")))
    held = run_benchmark(
        "equal_weight_hold",
        _bars(),
        weights,
        inr_to_paise(10000),
        proxy="close_of_day",
        blend=Decimal(0),
        schedule=None,
    )
    qty = {}
    for trade in held.trades:
        qty[trade.symbol] = qty.get(trade.symbol, 0) + trade.qty
    assert qty["A"] == qty["B"]
