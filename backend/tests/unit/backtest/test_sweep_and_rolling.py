"""Out-of-sample warning and a rolling SIP distribution."""

from datetime import date, timedelta
from decimal import Decimal

from app.domain.backtest.attribution import ladder
from app.domain.backtest.rolling import rolling_sip_xirr
from app.domain.backtest.sweep import degradation_pp, degraded, grid_cells, split_dates
from app.domain.money import inr_to_paise


def test_split_keeps_a_train_and_a_test_slice() -> None:
    dates = [date(2024, 1, 1) + timedelta(days=index) for index in range(10)]
    train, test = split_dates(dates, Decimal("0.7"))
    assert train[-1] < test[0]
    assert len(train) == 7
    assert len(test) == 3


def test_degradation_above_the_threshold_warns() -> None:
    gap = degradation_pp(Decimal("0.12"), Decimal("0.10"))
    assert gap == Decimal(2)
    assert degraded(gap, Decimal(1)) is True
    assert degraded(gap, Decimal(2)) is False


def test_grid_is_the_cartesian_product() -> None:
    assert grid_cells({"min_drop_pct": [0, 1], "scope": ["per_etf"]}) == [
        {"min_drop_pct": 0, "scope": "per_etf"},
        {"min_drop_pct": 1, "scope": "per_etf"},
    ]


def test_bootstrap_interval_is_deterministic() -> None:
    excess = [Decimal("0.001") * (1 if index % 2 == 0 else -1) for index in range(40)]
    named = [("reference", Decimal("0.05")), ("dip_timing", Decimal("0.08"))]
    steps = ladder(named, excess, block=5, samples=20, seed=42)
    again = ladder(named, excess, block=5, samples=20, seed=42)
    assert steps == again
    assert steps[1].increment == Decimal("0.03")
    assert steps[1].ci_low is not None and steps[1].ci_low <= steps[1].ci_high


def test_rolling_window_reports_min_median_max() -> None:
    closes = []
    day = date(2020, 1, 31)
    price = 100
    while day.year < 2023:
        closes.append((day, inr_to_paise(price)))
        price += 1
        month = day.month + 1
        year = day.year + (1 if month == 13 else 0)
        month = 1 if month == 13 else month
        day = date(year, month, 28)
    spread = rolling_sip_xirr(closes, window_years=1, monthly_paise=inr_to_paise(1000))
    assert spread is not None
    low, mid, high = spread
    assert low <= mid <= high
