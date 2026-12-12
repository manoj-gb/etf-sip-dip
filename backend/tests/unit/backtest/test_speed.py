"""SC-001: three ETFs across ten years stay under 30 seconds."""

import time
from datetime import date, timedelta
from decimal import Decimal

from app.domain.backtest.prices import Bar
from app.domain.backtest.simulator import simulate
from app.domain.money import inr_to_paise
from app.domain.sip.state import Rules, Tier


def test_three_etfs_ten_years_finishes_within_thirty_seconds() -> None:
    start = date(2014, 1, 1)
    days = []
    day = start
    while day < date(2024, 1, 1):
        if day.weekday() < 5:
            days.append(day)
        day += timedelta(days=1)
    bars = []
    for index, trading_day in enumerate(days):
        for symbol in ("A", "B", "C"):
            close = 10_000 + ((index + ord(symbol)) % 40) * 25
            bars.append(Bar(trading_day, symbol, close, close))
    rules = Rules(
        Decimal("0"),
        "per_etf",
        Decimal("1"),
        (Tier(Decimal("0"), Decimal("1"), Decimal("0")),),
        None,
        None,
        0,
        1,
        120,
        1,
        0,
        Decimal(0),
        Decimal("0.05"),
        False,
        None,
        Decimal("0.45"),
        "majority",
    )
    begun = time.perf_counter()
    result = simulate(
        bars,
        (("A", Decimal("0.34")), ("B", Decimal("0.33")), ("C", Decimal("0.33"))),
        rules,
        inr_to_paise(30000),
        proxy="close_of_day",
        blend=Decimal("0.5"),
        slippage_bps=0,
        schedule=None,
    )
    elapsed = time.perf_counter() - begun
    assert elapsed < 30
    assert len(result.verdicts) == len(days)
