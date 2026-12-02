"""Screener metric catalogue. Labels and units for filters; formulas live in metrics.py."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class MetricSpec:
    key: str
    label: str
    unit: str
    type: str
    filterable: bool
    sortable: bool
    direction_good: str
    description: str


def _spec(key: str, label: str, unit: str, direction: str, description: str) -> MetricSpec:
    return MetricSpec(key, label, unit, "number", True, True, direction, description)


METRICS: tuple[MetricSpec, ...] = (
    _spec("return_1d", "1D return", "pct", "higher", "Adjusted-close return over 1 session"),
    _spec("return_1w", "1W return", "pct", "higher", "Adjusted-close return over 5 sessions"),
    _spec("return_1m", "1M return", "pct", "higher", "Adjusted-close return over 21 sessions"),
    _spec("return_3m", "3M return", "pct", "higher", "Adjusted-close return over 63 sessions"),
    _spec("return_6m", "6M return", "pct", "higher", "Adjusted-close return over 126 sessions"),
    _spec("return_1y", "1Y return", "pct", "higher", "Adjusted-close return over 252 sessions"),
    _spec("cagr_3y", "3Y CAGR", "pct", "higher", "Annualised return over 756 sessions"),
    _spec("cagr_5y", "5Y CAGR", "pct", "higher", "Annualised return over 1260 sessions"),
    _spec("vol", "Volatility", "pct", "lower", "Annualised sample standard deviation of daily log returns"),
    _spec("beta", "Beta", "ratio", "lower", "Beta versus the configured benchmark"),
    _spec("alpha", "Alpha", "pct", "higher", "Jensen alpha versus the configured benchmark"),
    _spec("sharpe", "Sharpe", "ratio", "higher", "Annualised Sharpe using the configured risk-free rate"),
    _spec("sortino", "Sortino", "ratio", "higher", "Annualised Sortino using downside deviation"),
    _spec("max_dd", "Max drawdown", "pct", "higher", "Worst peak-to-trough decline"),
    _spec("tracking_error", "Tracking error", "pct", "lower", "Annualised standard deviation versus the index"),
    _spec("tracking_diff_1y", "Tracking difference 1Y", "pct", "higher", "ETF return minus index return over 1 year"),
    _spec("premium_pct", "Premium to iNAV", "pct", "lower", "Last price versus iNAV or end-of-day NAV"),
    _spec("avg_traded_value_3m", "Traded value 3M", "inr", "higher", "Average daily traded value over 63 sessions"),
    _spec("aum_inr", "AUM", "inr", "higher", "Assets under management in rupees"),
    _spec("expense_ratio_pct", "Expense ratio", "pct", "lower", "Total expense ratio in percent"),
    _spec("dist_sma_10", "Distance from SMA 10", "pct", "higher", "Price versus the 10-session average"),
    _spec("dist_sma_50", "Distance from SMA 50", "pct", "higher", "Price versus the 50-session average"),
    _spec("dist_sma_100", "Distance from SMA 100", "pct", "higher", "Price versus the 100-session average"),
    _spec("dist_sma_200", "Distance from SMA 200", "pct", "higher", "Price versus the 200-session average"),
    _spec("week52_pos", "52-week position", "ratio", "higher", "Position between the 252-session low and high"),
    _spec("dip_freq_60d", "Dip frequency 60D", "pct", "higher", "Share of 60 closes below the previous close"),
)

BY_KEY: dict[str, MetricSpec] = {item.key: item for item in METRICS}
