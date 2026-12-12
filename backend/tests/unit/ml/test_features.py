"""Past-only features. A value at day t may not change when later bars change."""

from datetime import date, timedelta
from decimal import Decimal

import pytest

from app.domain.etf.stored import StoredBar
from app.domain.ml.features import FeatureSpec, build_features

_SPEC = FeatureSpec(
    version="v1",
    return_days=(1, 3, 5, 10, 20),
    rsi_period=14,
    macd_fast=12,
    macd_slow=26,
    macd_signal=9,
    bollinger_period=20,
    bollinger_std=2.0,
    atr_period=14,
    sma_windows=(10, 50, 200),
    week52_days=252,
    vol_windows=(10, 20),
    volume_z_window=20,
    relative_strength_days=20,
    min_history_days=200,
)


def _bar(
    day: date,
    close: str,
    *,
    open_: str | None = None,
    high: str | None = None,
    low: str | None = None,
    volume: int = 1000,
    traded: str | None = None,
) -> StoredBar:
    price = Decimal(close)
    return StoredBar(
        symbol="NIFTYBEES",
        trading_date=day,
        open=Decimal(open_) if open_ is not None else price,
        high=Decimal(high) if high is not None else price + 1,
        low=Decimal(low) if low is not None else price - 1,
        close=price,
        adj_close=price,
        volume=volume,
        traded_value=Decimal(traded) if traded is not None else price * volume,
        source="test",
    )


def _series(n: int) -> list[StoredBar]:
    start = date(2024, 1, 1)
    bars = []
    for i in range(n):
        close = Decimal(100 + (i % 11))
        bars.append(
            _bar(
                start + timedelta(days=i),
                str(close),
                open_=str(close + 1),
                high=str(close + 2),
                low=str(close - 2),
                volume=1000 + i,
                traded=str((close + Decimal("0.5")) * (1000 + i)),
            )
        )
    return bars


def test_features_at_t_ignore_bars_after_t() -> None:
    bars = _series(300)
    full = build_features(bars, spec=_SPEC)
    for t in (0, 1, 15, 50, 199, 251, 299):
        prefix = build_features(bars[: t + 1], spec=_SPEC)
        assert prefix[-1] == full[t]


def test_changing_a_future_bar_leaves_earlier_features_unchanged() -> None:
    bars = _series(300)
    before = build_features(bars, spec=_SPEC)
    future = bars[-1]
    bars[-1] = _bar(
        future.trading_date,
        "1",
        open_="1",
        high="2",
        low="0.5",
        volume=9,
        traded="9",
    )
    after = build_features(bars, spec=_SPEC)
    assert after[:-1] == before[:-1]
    assert after[-1] != before[-1]


def test_warmup_rows_are_missing_rather_than_filled() -> None:
    rows = build_features(_series(30), spec=_SPEC)
    assert rows[0].values["return_1d"] is None
    assert rows[0].values["return_20d"] is None
    assert rows[0].values["rsi_14"] is None
    assert rows[0].values["dist_sma_200"] is None
    assert rows[0].complete is False
    assert all(row.complete is False for row in rows)
    assert rows[20].values["return_20d"] is not None
    assert rows[19].values["return_20d"] is None


def test_one_day_return_and_drops_match_the_bar() -> None:
    spec = FeatureSpec(
        version="v1",
        return_days=(1,),
        rsi_period=14,
        macd_fast=12,
        macd_slow=26,
        macd_signal=9,
        bollinger_period=20,
        bollinger_std=2.0,
        atr_period=14,
        sma_windows=(10,),
        week52_days=252,
        vol_windows=(10,),
        volume_z_window=20,
        relative_strength_days=20,
        min_history_days=200,
    )
    day0 = date(2024, 1, 2)
    bars = [
        _bar(day0, "100", open_="100", high="105", low="95", volume=1000, traded="100000"),
        _bar(day0 + timedelta(days=1), "90", open_="100", high="101", low="89", volume=2000, traded="180000"),
    ]
    row = build_features(bars, spec=spec)[1]
    assert row.values["return_1d"] == pytest.approx(-0.1)
    assert row.values["drop_vs_prev_close"] == pytest.approx(0.1)
    assert row.values["drop_vs_open"] == pytest.approx(0.1)
    assert row.values["drop_vs_vwap"] == pytest.approx(0.0)
    assert row.values["day_of_year"] == (day0 + timedelta(days=1)).timetuple().tm_yday


def test_short_window_indicators_match_hand_values() -> None:
    spec = FeatureSpec(
        version="v1",
        return_days=(1,),
        rsi_period=2,
        macd_fast=2,
        macd_slow=3,
        macd_signal=2,
        bollinger_period=2,
        bollinger_std=2.0,
        atr_period=2,
        sma_windows=(2,),
        week52_days=3,
        vol_windows=(2,),
        volume_z_window=2,
        relative_strength_days=1,
        min_history_days=3,
    )
    start = date(2024, 3, 1)
    bars = [
        _bar(start, "10", open_="10", high="10", low="8", volume=100),
        _bar(start + timedelta(days=1), "12", open_="12", high="12", low="9", volume=300),
        _bar(start + timedelta(days=2), "11", open_="11", high="11", low="7", volume=200),
        _bar(start + timedelta(days=3), "13", open_="13", high="14", low="12", volume=250),
        _bar(start + timedelta(days=4), "13", open_="13", high="13", low="12", volume=180),
    ]
    rows = build_features(bars, spec=spec)
    assert rows[2].values["rsi_2"] == pytest.approx(100 - 100 / 3)
    assert rows[3].values["rsi_2"] == pytest.approx(100 - 100 / 7)
    assert rows[1].values["dist_sma_2"] == pytest.approx(12 / 11 - 1)
    assert rows[1].values["bollinger_pct_b"] == pytest.approx(0.75)
    assert rows[2].values["atr_pct"] == pytest.approx(4 / 11)
    assert rows[2].values["week52_pos"] == pytest.approx(0.5)
    assert rows[1].values["volume_z"] == pytest.approx(100 / (20000**0.5))
    assert rows[2].values["macd_hist"] is None
    assert rows[3].values["macd_hist"] == pytest.approx(1 / 6)
    assert rows[2].complete is False
    assert rows[3].complete is True


def test_optional_index_vix_and_inav_are_past_only() -> None:
    spec = FeatureSpec(
        version="v1",
        return_days=(1,),
        rsi_period=14,
        macd_fast=12,
        macd_slow=26,
        macd_signal=9,
        bollinger_period=20,
        bollinger_std=2.0,
        atr_period=14,
        sma_windows=(10,),
        week52_days=5,
        vol_windows=(2,),
        volume_z_window=2,
        relative_strength_days=1,
        min_history_days=1,
    )
    start = date(2024, 6, 3)
    bars = [_bar(start + timedelta(days=i), str(100 + i)) for i in range(3)]
    index = [(bars[0].trading_date, Decimal("100")), (bars[1].trading_date, Decimal("110"))]
    vix = [(bars[0].trading_date, Decimal("12")), (bars[1].trading_date, Decimal("15"))]
    inav = [(bars[1].trading_date, Decimal("100"))]
    rows = build_features(bars, spec=spec, index=index, vix=vix, inav=inav)
    assert rows[1].values["rs_vs_index"] == pytest.approx((101 / 100 - 1) - (110 / 100 - 1))
    assert rows[1].values["vix_level"] == pytest.approx(15.0)
    assert rows[1].values["vix_change"] == pytest.approx(15 / 12 - 1)
    assert rows[1].values["premium_to_inav"] == pytest.approx(101 / 100 - 1)
    assert rows[2].values["vix_level"] is None
    assert rows[0].values["premium_to_inav"] is None


def test_float_prices_are_rejected() -> None:
    bar = _bar(date(2024, 1, 2), "100")
    broken = StoredBar(
        symbol=bar.symbol,
        trading_date=bar.trading_date,
        open=1.0,  # type: ignore[arg-type]
        high=bar.high,
        low=bar.low,
        close=bar.close,
        adj_close=bar.adj_close,
        volume=bar.volume,
        traded_value=bar.traded_value,
        source=bar.source,
    )
    with pytest.raises(TypeError):
        build_features([broken], spec=_SPEC)
