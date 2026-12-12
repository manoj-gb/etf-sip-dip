"""XIRR and drawdown on a series whose answer is known."""

from datetime import date
from decimal import Decimal

from app.domain.backtest.metrics import (
    average_cost,
    average_price,
    idle_cash_pct,
    max_drawdown,
    portfolio_xirr,
    sharpe,
    worst_month,
)


def test_xirr_is_ten_percent_over_a_365_day_year() -> None:
    rate = portfolio_xirr([(date(2021, 1, 1), -100_000), (date(2022, 1, 1), 110_000)])
    assert rate is not None
    assert abs(rate - Decimal("0.1")) < Decimal("0.0001")


def test_v_shaped_prices_draw_down_twenty_percent() -> None:
    assert max_drawdown([10000, 8000, 10000]) == Decimal("0.2")


def test_flat_returns_have_no_sharpe() -> None:
    assert sharpe([Decimal("0.01"), Decimal("0.01")]) == 0


def test_worst_month_is_the_minimum() -> None:
    assert worst_month([Decimal("-0.05"), Decimal("0.02")]) == Decimal("-0.05")


def test_average_cost_against_the_time_average_price() -> None:
    assert average_cost([(2, 100), (2, 80)]) == Decimal(90)
    assert average_price([100, 80, 60]) == Decimal(80)


def test_idle_cash_is_carry_over_invested() -> None:
    assert idle_cash_pct([100, 300], [1000, 1000]) == Decimal("0.2")
