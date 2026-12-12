"""ETF metric formulas.

Prices and rates are Decimal. A float is rejected. Volatility is the sample
standard deviation of daily log returns. Sharpe and Sortino use simple daily
returns. Sortino's downside deviation divides by every return in the window.
Dip frequency counts closes below the previous close. A 15:00 print is not
available yet, so the daily close is the v1 definition.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

_SIX = Decimal("0.000001")
_PAISE = Decimal("0.01")


@dataclass(frozen=True)
class MetricValue:
    value: Decimal | None
    unit: str
    reason: str | None = None


def period_return(closes: Sequence[Decimal], sessions: int) -> MetricValue:
    ratio = _period_ratio(closes, sessions)
    if ratio is None:
        return _missing("pct")
    return MetricValue(_pct(ratio), "pct")


def cagr(closes: Sequence[Decimal], sessions: int, *, trading_days_per_year: int = 252) -> MetricValue:
    prices = _prices(closes)
    if sessions < 1 or len(prices) < sessions + 1:
        return _missing("pct")
    start = prices[-(sessions + 1)]
    if start == 0:
        return _undefined("pct")
    growth = prices[-1] / start
    annual = growth ** (Decimal(trading_days_per_year) / Decimal(sessions)) - 1
    return MetricValue(_pct(annual), "pct")


def volatility(closes: Sequence[Decimal], sessions: int, *, trading_days_per_year: int = 252) -> MetricValue:
    logs = _log_returns(closes, sessions)
    if logs is None:
        return _missing("pct")
    annual = _sample_stdev(logs) * Decimal(trading_days_per_year).sqrt()
    return MetricValue(_pct(annual), "pct")


def beta(etf_closes: Sequence[Decimal], bench_closes: Sequence[Decimal], sessions: int) -> MetricValue:
    value, reason = _beta_ratio(etf_closes, bench_closes, sessions)
    if value is None:
        return MetricValue(None, "ratio", reason)
    return MetricValue(_ratio(value), "ratio")


def jensen_alpha(
    etf_closes: Sequence[Decimal],
    bench_closes: Sequence[Decimal],
    sessions: int,
    risk_free_annual: Decimal,
    *,
    trading_days_per_year: int = 252,
) -> MetricValue:
    slope, reason = _beta_ratio(etf_closes, bench_closes, sessions)
    if slope is None:
        return MetricValue(None, "pct", reason)
    etf = _cagr_ratio(etf_closes, sessions, trading_days_per_year)
    bench = _cagr_ratio(bench_closes, sessions, trading_days_per_year)
    if etf is None or bench is None:
        return _missing("pct")
    rf = _rate(risk_free_annual)
    alpha = etf - (rf + slope * (bench - rf))
    return MetricValue(_pct(alpha), "pct")


def sharpe(
    closes: Sequence[Decimal],
    sessions: int,
    risk_free_annual: Decimal,
    *,
    trading_days_per_year: int = 252,
) -> MetricValue:
    returns = _simple_returns(closes, sessions)
    if returns is None:
        return _missing("ratio")
    sigma = _sample_stdev(returns)
    if sigma == 0:
        return _undefined("ratio")
    rf_daily = _rate(risk_free_annual) / Decimal(trading_days_per_year)
    value = (_mean(returns) - rf_daily) / sigma * Decimal(trading_days_per_year).sqrt()
    return MetricValue(_ratio(value), "ratio")


def sortino(
    closes: Sequence[Decimal],
    sessions: int,
    risk_free_annual: Decimal,
    *,
    trading_days_per_year: int = 252,
) -> MetricValue:
    returns = _simple_returns(closes, sessions)
    if returns is None:
        return _missing("ratio")
    rf_daily = _rate(risk_free_annual) / Decimal(trading_days_per_year)
    downside = [(item - rf_daily) ** 2 if item < rf_daily else Decimal(0) for item in returns]
    deviation = (sum(downside, Decimal(0)) / Decimal(len(returns))).sqrt()
    if deviation == 0:
        return _undefined("ratio")
    value = (_mean(returns) - rf_daily) / deviation * Decimal(trading_days_per_year).sqrt()
    return MetricValue(_ratio(value), "ratio")


def max_drawdown(closes: Sequence[Decimal]) -> MetricValue:
    prices = _prices(closes)
    if len(prices) < 2:
        return _missing("pct")
    peak = prices[0]
    worst = Decimal(0)
    for price in prices:
        if price > peak:
            peak = price
        if peak == 0:
            return _undefined("pct")
        worst = min(worst, price / peak - 1)
    return MetricValue(_pct(worst), "pct")


def tracking_difference(etf_closes: Sequence[Decimal], index_closes: Sequence[Decimal], sessions: int) -> MetricValue:
    etf = _period_ratio(etf_closes, sessions)
    index = _period_ratio(index_closes, sessions)
    if etf is None or index is None:
        return _missing("pct")
    return MetricValue(_pct(etf - index), "pct")


def tracking_error(
    etf_closes: Sequence[Decimal],
    index_closes: Sequence[Decimal],
    sessions: int,
    *,
    trading_days_per_year: int = 252,
) -> MetricValue:
    etf = _simple_returns(etf_closes, sessions)
    index = _simple_returns(index_closes, sessions)
    if etf is None or index is None:
        return _missing("pct")
    excess = [left - right for left, right in zip(etf, index, strict=True)]
    annual = _sample_stdev(excess) * Decimal(trading_days_per_year).sqrt()
    return MetricValue(_pct(annual), "pct")


def premium_discount(ltp: Decimal | None, inav: Decimal | None) -> MetricValue:
    if ltp is None or inav is None:
        return MetricValue(None, "pct", "missing_inav")
    price = _price(ltp)
    nav = _price(inav)
    if nav <= 0:
        return MetricValue(None, "pct", "missing_inav")
    return MetricValue(_pct(price / nav - 1), "pct")


def average_traded_value(values: Sequence[Decimal], sessions: int) -> MetricValue:
    amounts = _prices(values)
    if sessions < 1 or len(amounts) < sessions:
        return _missing("inr")
    average = _mean(amounts[-sessions:])
    return MetricValue(average.quantize(_PAISE, rounding=ROUND_HALF_UP), "inr")


def sma_distance(closes: Sequence[Decimal], window: int) -> MetricValue:
    prices = _prices(closes)
    if window < 1 or len(prices) < window:
        return _missing("pct")
    average = _mean(prices[-window:])
    if average == 0:
        return _undefined("pct")
    return MetricValue(_pct(prices[-1] / average - 1), "pct")


def week52_position(closes: Sequence[Decimal], sessions: int) -> MetricValue:
    prices = _prices(closes)
    if sessions < 2 or len(prices) < sessions:
        return _missing("ratio")
    window = prices[-sessions:]
    low = min(window)
    high = max(window)
    if high == low:
        return _undefined("ratio")
    return MetricValue(_ratio((prices[-1] - low) / (high - low)), "ratio")


def dip_frequency(
    closes: Sequence[Decimal],
    sessions: int,
    *,
    method: str = "close_vs_prev_close",
    intraday: Sequence[Decimal] | None = None,
) -> MetricValue:
    if method == "intraday_vs_prev_close":
        if not intraday:
            return MetricValue(None, "pct", "no_intraday")
        closes = intraday
    elif method != "close_vs_prev_close":
        return MetricValue(None, "pct", "unsupported_dip_source")
    prices = _prices(closes)
    if sessions < 1 or len(prices) < sessions + 1:
        return _missing("pct")
    window = prices[-(sessions + 1) :]
    downs = sum(1 for index in range(1, len(window)) if window[index] < window[index - 1])
    return MetricValue(_pct(Decimal(downs) / Decimal(sessions)), "pct")


def metric_snapshot(
    closes: Sequence[Decimal],
    *,
    benchmark: Sequence[Decimal] | None = None,
    index_tri: Sequence[Decimal] | None = None,
    traded_values: Sequence[Decimal] | None = None,
    ltp: Decimal | None = None,
    inav: Decimal | None = None,
    aum_inr: Decimal | None = None,
    expense_ratio_pct: Decimal | None = None,
    risk_free_annual: Decimal,
    trading_days_per_year: int = 252,
    dip_frequency_method: str = "close_vs_prev_close",
) -> dict[str, MetricValue]:
    year = trading_days_per_year
    snapshot: dict[str, MetricValue] = {
        "return_1d": period_return(closes, 1),
        "return_1w": period_return(closes, 5),
        "return_1m": period_return(closes, 21),
        "return_3m": period_return(closes, 63),
        "return_6m": period_return(closes, 126),
        "return_1y": period_return(closes, year),
        "cagr_3y": cagr(closes, year * 3, trading_days_per_year=year),
        "cagr_5y": cagr(closes, year * 5, trading_days_per_year=year),
        "vol": volatility(closes, year, trading_days_per_year=year),
        "sharpe": sharpe(closes, year, risk_free_annual, trading_days_per_year=year),
        "sortino": sortino(closes, year, risk_free_annual, trading_days_per_year=year),
        "max_dd": max_drawdown(closes),
        "premium_pct": premium_discount(ltp, inav),
        "dip_freq_60d": dip_frequency(closes, 60, method=dip_frequency_method),
        "week52_pos": week52_position(closes, year),
        "avg_traded_value_3m": (
            average_traded_value(traded_values, 63) if traded_values is not None else _missing("inr")
        ),
        "aum_inr": _money(aum_inr),
        "expense_ratio_pct": _given_pct(expense_ratio_pct),
    }
    for window in (10, 50, 100, 200):
        snapshot[f"dist_sma_{window}"] = sma_distance(closes, window)
    if benchmark is None:
        snapshot["beta"] = MetricValue(None, "ratio", "missing_index")
        snapshot["alpha"] = MetricValue(None, "pct", "missing_index")
    else:
        snapshot["beta"] = beta(closes, benchmark, year)
        snapshot["alpha"] = jensen_alpha(closes, benchmark, year, risk_free_annual, trading_days_per_year=year)
    if index_tri is None:
        snapshot["tracking_error"] = MetricValue(None, "pct", "missing_index")
        snapshot["tracking_diff_1y"] = MetricValue(None, "pct", "missing_index")
    else:
        snapshot["tracking_error"] = tracking_error(closes, index_tri, year, trading_days_per_year=year)
        snapshot["tracking_diff_1y"] = tracking_difference(closes, index_tri, year)
    return snapshot


def _missing(unit: str) -> MetricValue:
    return MetricValue(None, unit, "insufficient_history")


def _undefined(unit: str) -> MetricValue:
    return MetricValue(None, unit, "undefined")


def _pct(ratio: Decimal) -> Decimal:
    return (ratio * Decimal(100)).quantize(_SIX, rounding=ROUND_HALF_UP)


def _ratio(value: Decimal) -> Decimal:
    return value.quantize(_SIX, rounding=ROUND_HALF_UP)


def _price(value: Decimal | int | str) -> Decimal:
    if isinstance(value, float):
        raise TypeError("prices must not be float")
    if isinstance(value, Decimal):
        return value
    return Decimal(value)


def _rate(value: Decimal) -> Decimal:
    if isinstance(value, float):
        raise TypeError("rates must not be float")
    return value if isinstance(value, Decimal) else Decimal(value)


def _prices(values: Sequence[Decimal]) -> list[Decimal]:
    return [_price(value) for value in values]


def _mean(values: list[Decimal]) -> Decimal:
    return sum(values, Decimal(0)) / Decimal(len(values))


def _sample_stdev(values: list[Decimal]) -> Decimal:
    center = _mean(values)
    variance = sum((item - center) ** 2 for item in values) / Decimal(len(values) - 1)
    return variance.sqrt()


def _simple_returns(closes: Sequence[Decimal], sessions: int) -> list[Decimal] | None:
    prices = _prices(closes)
    if sessions < 2 or len(prices) < sessions + 1:
        return None
    window = prices[-(sessions + 1) :]
    return [window[index] / window[index - 1] - 1 for index in range(1, len(window))]


def _log_returns(closes: Sequence[Decimal], sessions: int) -> list[Decimal] | None:
    prices = _prices(closes)
    if sessions < 2 or len(prices) < sessions + 1:
        return None
    window = prices[-(sessions + 1) :]
    return [(window[index] / window[index - 1]).ln() for index in range(1, len(window))]


def _period_ratio(closes: Sequence[Decimal], sessions: int) -> Decimal | None:
    prices = _prices(closes)
    if sessions < 1 or len(prices) < sessions + 1:
        return None
    start = prices[-(sessions + 1)]
    if start == 0:
        return None
    return prices[-1] / start - 1


def _cagr_ratio(closes: Sequence[Decimal], sessions: int, trading_days_per_year: int) -> Decimal | None:
    prices = _prices(closes)
    if sessions < 1 or len(prices) < sessions + 1:
        return None
    start = prices[-(sessions + 1)]
    if start == 0:
        return None
    growth = prices[-1] / start
    return growth ** (Decimal(trading_days_per_year) / Decimal(sessions)) - 1


def _beta_ratio(
    etf_closes: Sequence[Decimal], bench_closes: Sequence[Decimal], sessions: int
) -> tuple[Decimal | None, str | None]:
    etf = _simple_returns(etf_closes, sessions)
    bench = _simple_returns(bench_closes, sessions)
    if etf is None or bench is None:
        return None, "insufficient_history"
    variance = _sample_stdev(bench) ** 2
    if variance == 0:
        return None, "undefined"
    etf_mean = _mean(etf)
    bench_mean = _mean(bench)
    covariance = sum((left - etf_mean) * (right - bench_mean) for left, right in zip(etf, bench, strict=True))
    covariance = covariance / Decimal(len(etf) - 1)
    return covariance / variance, None


def _money(value: Decimal | None) -> MetricValue:
    if value is None:
        return MetricValue(None, "inr", "missing_fundamentals")
    return MetricValue(_price(value).quantize(_PAISE, rounding=ROUND_HALF_UP), "inr")


def _given_pct(value: Decimal | None) -> MetricValue:
    if value is None:
        return MetricValue(None, "pct", "missing_fundamentals")
    return MetricValue(_rate(value).quantize(_SIX, rounding=ROUND_HALF_UP), "pct")
