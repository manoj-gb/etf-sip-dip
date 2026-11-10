from datetime import date

from hypothesis import given
from hypothesis import strategies as st

from app.domain.calendar import is_trading_day, next_trading_day, trading_days_in_month


def test_weekend_is_closed_unless_special_session() -> None:
    saturday = date(2026, 11, 14)
    assert is_trading_day(saturday, set(), set()) is False
    assert is_trading_day(saturday, set(), {saturday}) is True


def test_holiday_is_closed_and_next_day_skips_it() -> None:
    wednesday = date(2026, 11, 11)
    thursday = date(2026, 11, 12)
    holidays = {wednesday}
    assert is_trading_day(wednesday, holidays, set()) is False
    assert next_trading_day(date(2026, 11, 10), holidays, set()) == thursday


def test_month_counts_only_trading_days() -> None:
    days = trading_days_in_month(2026, 11, {date(2026, 11, 11)}, set())
    assert date(2026, 11, 11) not in days
    assert date(2026, 11, 14) not in days
    assert date(2026, 11, 10) in days


@given(st.dates(min_value=date(2026, 1, 1), max_value=date(2026, 6, 1)))
def test_next_trading_day_is_later_and_open(day: date) -> None:
    nxt = next_trading_day(day, set(), set())
    assert nxt > day
    assert is_trading_day(nxt, set(), set())
