"""Past-only features. Row t is a function of bars at or before t.

Prices arrive as Decimal and become float here. Ratio features are not money.
Bollinger %B uses the population standard deviation. Realised vol and the
volume z-score use the sample standard deviation. RSI, ATR, and MACD use the
Wilder / EMA conventions: the seed is a simple average of the first window.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from app.domain.etf.stored import StoredBar

_OPTIONAL = frozenset(
    {"premium_to_inav", "rs_vs_index", "vix_level", "vix_change", "fii_net_inr", "dii_net_inr"}
)


@dataclass(frozen=True)
class FeatureSpec:
    version: str
    return_days: tuple[int, ...]
    rsi_period: int
    macd_fast: int
    macd_slow: int
    macd_signal: int
    bollinger_period: int
    bollinger_std: float
    atr_period: int
    sma_windows: tuple[int, ...]
    week52_days: int
    vol_windows: tuple[int, ...]
    volume_z_window: int
    relative_strength_days: int
    min_history_days: int


@dataclass(frozen=True)
class FeatureRow:
    trading_date: date
    values: dict[str, float | None]
    complete: bool


def build_features(
    bars: list[StoredBar],
    *,
    spec: FeatureSpec,
    index: list[tuple[date, Decimal]] | None = None,
    vix: list[tuple[date, Decimal]] | None = None,
    inav: list[tuple[date, Decimal | None]] | None = None,
    flows: list[tuple[date, Decimal, Decimal]] | None = None,
) -> list[FeatureRow]:
    ordered = sorted(bars, key=lambda bar: bar.trading_date)
    closes = [_num(bar.close) for bar in ordered]
    opens = [_num(bar.open) for bar in ordered]
    highs = [_num(bar.high) for bar in ordered]
    lows = [_num(bar.low) for bar in ordered]
    volumes = [float(bar.volume) for bar in ordered]
    vwaps = [_vwap(bar) for bar in ordered]
    index_by_date = _by_date(index)
    vix_by_date = _by_date(vix)
    inav_by_date = _by_date(inav)
    flow_by_date = _flows_by_date(flows)
    rsi = _rsi_series(closes, spec.rsi_period)
    macd = _macd_hist(closes, spec.macd_fast, spec.macd_slow, spec.macd_signal)
    atr = _atr_pct(highs, lows, closes, spec.atr_period)
    rows: list[FeatureRow] = []
    for i, bar in enumerate(ordered):
        values: dict[str, float | None] = {}
        for days in spec.return_days:
            values[f"return_{days}d"] = _ratio(closes, i, days)
        values["drop_vs_prev_close"] = _drop(closes[i - 1], closes[i]) if i else None
        values["drop_vs_open"] = _drop(opens[i], closes[i])
        values["drop_vs_vwap"] = _drop(vwaps[i], closes[i]) if vwaps[i] is not None else None
        values[f"rsi_{spec.rsi_period}"] = rsi[i]
        values["macd_hist"] = macd[i]
        values["bollinger_pct_b"] = _bollinger(closes, i, spec.bollinger_period, spec.bollinger_std)
        values["atr_pct"] = atr[i]
        for window in spec.sma_windows:
            values[f"dist_sma_{window}"] = _sma_distance(closes, i, window)
        values["week52_pos"] = _position(closes, i, spec.week52_days)
        for window in spec.vol_windows:
            values[f"vol_{window}"] = _realised_vol(closes, i, window)
        values["volume_z"] = _zscore(volumes, i, spec.volume_z_window)
        values["premium_to_inav"] = _premium(closes[i], inav_by_date.get(bar.trading_date))
        values["rs_vs_index"] = _relative(ordered, closes, i, index_by_date, spec.relative_strength_days)
        values["vix_level"] = vix_by_date.get(bar.trading_date)
        values["vix_change"] = _change(ordered, i, vix_by_date)
        fii, dii = flow_by_date.get(bar.trading_date, (None, None))
        values["fii_net_inr"] = fii
        values["dii_net_inr"] = dii
        values["day_of_year"] = float(bar.trading_date.timetuple().tm_yday)
        ready = i + 1 >= spec.min_history_days and all(
            values[key] is not None for key in values if key not in _OPTIONAL
        )
        rows.append(FeatureRow(bar.trading_date, values, ready))
    return rows


def _num(value: Decimal) -> float:
    if isinstance(value, float) or not isinstance(value, Decimal):
        raise TypeError("prices must not be float")
    return float(value)


def _vwap(bar: StoredBar) -> float | None:
    traded = _num(bar.traded_value)
    if bar.volume == 0:
        return None
    return traded / float(bar.volume)


def _by_date(points: Sequence[tuple[date, Decimal | None]] | None) -> dict[date, float | None]:
    if not points:
        return {}
    mapped: dict[date, float | None] = {}
    for day, value in points:
        mapped[day] = None if value is None else _num(value)
    return mapped


def _flows_by_date(
    points: Sequence[tuple[date, Decimal, Decimal]] | None,
) -> dict[date, tuple[float, float]]:
    if not points:
        return {}
    return {day: (_num(fii), _num(dii)) for day, fii, dii in points}


def _drop(reference: float | None, close: float) -> float | None:
    if reference in (None, 0):
        return None
    return (reference - close) / reference


def _ratio(closes: list[float], index: int, days: int) -> float | None:
    if index < days or closes[index - days] == 0:
        return None
    return closes[index] / closes[index - days] - 1


def _rsi_series(closes: list[float], period: int) -> list[float | None]:
    out: list[float | None] = [None] * len(closes)
    if period < 1 or len(closes) <= period:
        return out
    gains = [max(closes[i] - closes[i - 1], 0.0) for i in range(1, period + 1)]
    losses = [max(closes[i - 1] - closes[i], 0.0) for i in range(1, period + 1)]
    avg_gain = sum(gains) / period
    avg_loss = sum(losses) / period
    out[period] = _rsi(avg_gain, avg_loss)
    for i in range(period + 1, len(closes)):
        change = closes[i] - closes[i - 1]
        avg_gain = (avg_gain * (period - 1) + max(change, 0.0)) / period
        avg_loss = (avg_loss * (period - 1) + max(-change, 0.0)) / period
        out[i] = _rsi(avg_gain, avg_loss)
    return out


def _rsi(avg_gain: float, avg_loss: float) -> float:
    if avg_loss == 0:
        return 100.0
    return 100.0 - 100.0 / (1.0 + avg_gain / avg_loss)


def _ema(values: list[float], period: int) -> list[float | None]:
    out: list[float | None] = [None] * len(values)
    if period < 1 or len(values) < period:
        return out
    out[period - 1] = sum(values[:period]) / period
    k = 2 / (period + 1)
    for i in range(period, len(values)):
        previous = out[i - 1]
        assert previous is not None
        out[i] = values[i] * k + previous * (1 - k)
    return out


def _macd_hist(closes: list[float], fast: int, slow: int, signal: int) -> list[float | None]:
    fast_ema = _ema(closes, fast)
    slow_ema = _ema(closes, slow)
    line: list[float | None] = [None] * len(closes)
    for i, (left, right) in enumerate(zip(fast_ema, slow_ema, strict=True)):
        if left is not None and right is not None:
            line[i] = left - right
    first = next((i for i, value in enumerate(line) if value is not None), None)
    hist: list[float | None] = [None] * len(closes)
    if first is None:
        return hist
    macd = [value for value in line[first:] if value is not None]
    if len(macd) != len(line) - first:
        return hist
    for offset, value in enumerate(_ema(macd, signal)):
        if value is not None:
            hist[first + offset] = macd[offset] - value
    return hist


def _bollinger(closes: list[float], index: int, period: int, width: float) -> float | None:
    if period < 1 or index + 1 < period:
        return None
    window = closes[index + 1 - period : index + 1]
    mid = sum(window) / period
    variance = sum((item - mid) ** 2 for item in window) / period
    if variance == 0:
        return None
    std = variance**0.5
    lower = mid - width * std
    band = 2 * width * std
    if band == 0:
        return None
    return (closes[index] - lower) / band


def _atr_pct(highs: list[float], lows: list[float], closes: list[float], period: int) -> list[float | None]:
    out: list[float | None] = [None] * len(closes)
    if period < 1 or len(closes) <= period:
        return out
    ranges: list[float] = []
    for i in range(1, len(closes)):
        ranges.append(max(highs[i] - lows[i], abs(highs[i] - closes[i - 1]), abs(lows[i] - closes[i - 1])))
    avg = sum(ranges[:period]) / period
    out[period] = None if closes[period] == 0 else avg / closes[period]
    for i in range(period + 1, len(closes)):
        avg = (avg * (period - 1) + ranges[i - 1]) / period
        out[i] = None if closes[i] == 0 else avg / closes[i]
    return out


def _sma_distance(closes: list[float], index: int, window: int) -> float | None:
    if window < 1 or index + 1 < window:
        return None
    average = sum(closes[index + 1 - window : index + 1]) / window
    if average == 0:
        return None
    return closes[index] / average - 1


def _position(closes: list[float], index: int, sessions: int) -> float | None:
    if sessions < 2 or index + 1 < sessions:
        return None
    window = closes[index + 1 - sessions : index + 1]
    low = min(window)
    high = max(window)
    if high == low:
        return None
    return (closes[index] - low) / (high - low)


def _realised_vol(closes: list[float], index: int, window: int) -> float | None:
    if window < 2 or index < window:
        return None
    returns: list[float] = []
    for j in range(index - window + 1, index + 1):
        if closes[j - 1] == 0:
            return None
        returns.append(closes[j] / closes[j - 1] - 1)
    return _sample_stdev(returns)


def _zscore(values: list[float], index: int, window: int) -> float | None:
    if window < 2 or index + 1 < window:
        return None
    sample = values[index + 1 - window : index + 1]
    sigma = _sample_stdev(sample)
    if sigma == 0:
        return None
    return (values[index] - sum(sample) / window) / sigma


def _sample_stdev(values: list[float]) -> float:
    center = sum(values) / len(values)
    variance = sum((item - center) ** 2 for item in values) / (len(values) - 1)
    return variance**0.5


def _premium(close: float, inav: float | None) -> float | None:
    if inav in (None, 0):
        return None
    return close / inav - 1


def _relative(
    bars: list[StoredBar],
    closes: list[float],
    index: int,
    index_by_date: dict[date, float | None],
    days: int,
) -> float | None:
    if index < days or closes[index - days] == 0:
        return None
    start = index_by_date.get(bars[index - days].trading_date)
    end = index_by_date.get(bars[index].trading_date)
    if start in (None, 0) or end is None:
        return None
    return (closes[index] / closes[index - days] - 1) - (end / start - 1)


def _change(bars: list[StoredBar], index: int, series: dict[date, float | None]) -> float | None:
    today = series.get(bars[index].trading_date)
    if today is None or index == 0:
        return None
    previous = series.get(bars[index - 1].trading_date)
    if previous in (None, 0):
        return None
    return today / previous - 1
