"""Golden checks for ETF metric formulas. Research formulas, no I/O."""

from __future__ import annotations

import json
from decimal import Decimal
from pathlib import Path

import pytest

from app.domain.etf.metrics import (
    MetricValue,
    average_traded_value,
    beta,
    cagr,
    dip_frequency,
    jensen_alpha,
    max_drawdown,
    metric_snapshot,
    period_return,
    premium_discount,
    sharpe,
    sma_distance,
    sortino,
    tracking_difference,
    tracking_error,
    volatility,
    week52_position,
)

FIXTURE = Path(__file__).parent / "fixtures" / "golden_metrics.json"


def _load() -> dict:
    return json.loads(FIXTURE.read_text(encoding="utf-8"))


def _decimals(values: list[str]) -> list[Decimal]:
    return [Decimal(value) for value in values]


def test_golden_formulas_match_the_fixture() -> None:
    raw = _load()
    closes = _decimals(raw["closes"])
    bench = _decimals(raw["benchmark"])
    sessions = raw["sessions"]
    rf = Decimal(raw["risk_free_annual"])
    year = raw["trading_days_per_year"]
    expected = raw["expected"]

    assert period_return(closes, 1) == MetricValue(Decimal(expected["return_1d_pct"]), "pct")
    assert period_return(closes, sessions) == MetricValue(Decimal(expected["return_window_pct"]), "pct")
    assert cagr(closes, sessions, trading_days_per_year=year) == MetricValue(Decimal(expected["cagr_pct"]), "pct")
    assert volatility(closes, sessions, trading_days_per_year=year) == MetricValue(
        Decimal(expected["volatility_pct"]), "pct"
    )
    assert sharpe(closes, sessions, rf, trading_days_per_year=year) == MetricValue(Decimal(expected["sharpe"]), "ratio")
    assert sortino(closes, sessions, rf, trading_days_per_year=year) == MetricValue(
        Decimal(expected["sortino"]), "ratio"
    )
    assert max_drawdown(closes) == MetricValue(Decimal(expected["max_drawdown_pct"]), "pct")
    assert sma_distance(closes, raw["sma_window"]) == MetricValue(Decimal(expected["sma_distance_pct"]), "pct")
    assert dip_frequency(closes, sessions) == MetricValue(Decimal(expected["dip_frequency_pct"]), "pct")
    assert beta(closes, bench, sessions) == MetricValue(Decimal(expected["beta"]), "ratio")
    assert jensen_alpha(closes, bench, sessions, rf, trading_days_per_year=year) == MetricValue(
        Decimal(expected["alpha_pct"]), "pct"
    )
    assert tracking_difference(closes, bench, sessions) == MetricValue(
        Decimal(expected["tracking_difference_pct"]), "pct"
    )
    assert tracking_error(closes, bench, sessions, trading_days_per_year=year) == MetricValue(
        Decimal(expected["tracking_error_pct"]), "pct"
    )
    assert week52_position(closes, sessions) == MetricValue(Decimal(expected["week52_position"]), "ratio")
    assert premium_discount(Decimal("105"), Decimal("100")) == MetricValue(Decimal(expected["premium_pct"]), "pct")
    assert average_traded_value(_decimals(raw["traded_values"]), raw["traded_sessions"]) == MetricValue(
        Decimal(expected["avg_traded_value_inr"]), "inr"
    )


def test_short_history_is_missing_not_zero() -> None:
    closes = _decimals(_load()["closes"])
    missing = period_return(closes, 252)
    assert missing.value is None
    assert missing.reason == "insufficient_history"
    assert missing.value != Decimal(0)


def test_week52_position_uses_high_and_low() -> None:
    closes = [Decimal("10"), Decimal("12"), Decimal("8"), Decimal("11")]
    assert week52_position(closes, 4) == MetricValue(Decimal("0.750000"), "ratio")


def test_flat_prices_leave_sharpe_undefined() -> None:
    closes = [Decimal("100"), Decimal("100"), Decimal("100")]
    result = sharpe(closes, 2, Decimal("0.065"))
    assert result.value is None
    assert result.reason == "undefined"


def test_missing_inav_is_not_a_zero_premium() -> None:
    result = premium_discount(Decimal("100"), None)
    assert result.value is None
    assert result.reason == "missing_inav"


def test_dip_frequency_counts_closes_below_the_previous_close() -> None:
    closes = [Decimal("10"), Decimal("9"), Decimal("9"), Decimal("8")]
    assert dip_frequency(closes, 3) == MetricValue(Decimal("66.666667"), "pct")


def test_intraday_dip_frequency_stays_empty_until_a_series_is_passed() -> None:
    closes = [Decimal("10"), Decimal("9"), Decimal("8")]
    missing = dip_frequency(closes, 2, method="intraday_vs_prev_close")
    assert missing.reason == "no_intraday"
    counted = dip_frequency(closes, 2, method="intraday_vs_prev_close", intraday=closes)
    assert counted.value == Decimal("100.000000")


def test_float_prices_are_rejected() -> None:
    with pytest.raises(TypeError):
        period_return([Decimal("100"), 110.0], 1)


def test_snapshot_reports_as_of_window_and_missing_index() -> None:
    closes = _decimals(_load()["closes"])
    snapshot = metric_snapshot(closes, risk_free_annual=Decimal("0.065"))
    assert snapshot["return_1d"] == MetricValue(Decimal("2.803738"), "pct")
    assert snapshot["return_1y"].reason == "insufficient_history"
    assert snapshot["tracking_error"].reason == "missing_index"
    assert snapshot["dip_freq_60d"].reason == "insufficient_history"
    assert snapshot["expense_ratio_pct"].reason == "missing_fundamentals"
