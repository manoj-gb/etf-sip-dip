"""SC-001: a 250-ETF screen finishes in under 300 ms."""

from __future__ import annotations

from decimal import Decimal
from time import perf_counter

from app.domain.etf.screener import MetricFilter, ScreenQuery, ScreenRow, screen


def test_full_universe_screen_is_under_300ms() -> None:
    rows = [
        ScreenRow(
            f"ETF{index:03d}",
            f"Fund {index}",
            "EQUITY" if index % 2 == 0 else "DEBT",
            "active",
            "IN",
            "AMC",
            "Nifty Smallcap 250",
            {"expense_ratio_pct": {"value": "0.20", "unit": "pct", "reason": None}},
        )
        for index in range(250)
    ]
    query = ScreenQuery(
        categories=("EQUITY",),
        filters=(MetricFilter("expense_ratio_pct", None, Decimal("0.3")),),
        sort_metric="expense_ratio_pct",
        sort_dir="asc",
    )
    started = perf_counter()
    page = screen(rows, query)
    elapsed = perf_counter() - started
    assert page.total == 125
    assert elapsed < 0.3
