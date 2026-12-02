"""SC-002: returns and tracking error stay within 0.05 percentage points of an independent calculation."""

from __future__ import annotations

import math
import statistics
from decimal import Decimal

from app.domain.etf.metrics import period_return, tracking_error

SERIES = [
    [Decimal(value) for value in "100 101 102 101 103 104".split()],
    [Decimal(value) for value in "50 49 51 52 50 53".split()],
    [Decimal(value) for value in "200 198 205 207 202 210".split()],
    [Decimal(value) for value in "80 81 80 82 83 82".split()],
    [Decimal(value) for value in "120 121 119 122 124 123".split()],
    [Decimal(value) for value in "30 31 32 31 33 34".split()],
    [Decimal(value) for value in "70 69 71 70 72 74".split()],
    [Decimal(value) for value in "15 16 15 17 16 18".split()],
    [Decimal(value) for value in "90 92 91 93 95 94".split()],
    [Decimal(value) for value in "40 41 43 42 44 46".split()],
]
BENCH = [Decimal(value) for value in "100 100 101 102 101 103".split()]


def test_ten_series_match_an_independent_reference() -> None:
    for closes in SERIES:
        expected = (closes[-1] / closes[-6] - 1) * 100
        got = period_return(closes, 5).value
        assert got is not None
        assert abs(got - expected) < Decimal("0.05")
        reference = _reference_tracking_error(closes, BENCH)
        actual = tracking_error(closes, BENCH, 5, trading_days_per_year=252).value
        assert actual is not None
        assert abs(actual - reference) < Decimal("0.05")


def _reference_tracking_error(etf: list[Decimal], bench: list[Decimal]) -> Decimal:
    excess = [float(etf[i] / etf[i - 1] - 1 - (bench[i] / bench[i - 1] - 1)) for i in range(1, len(etf))]
    annual = statistics.stdev(excess) * math.sqrt(252) * 100
    return Decimal(str(annual))
