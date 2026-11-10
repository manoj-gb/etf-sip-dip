"""Trading-day calculations. Holidays and special sessions are inputs."""

from __future__ import annotations

import calendar as cal
from datetime import date, timedelta


def is_trading_day(day: date, holidays: set[date], special_sessions: set[date]) -> bool:
    if day in special_sessions:
        return True
    if day.weekday() >= 5:
        return False
    return day not in holidays


def next_trading_day(day: date, holidays: set[date], special_sessions: set[date]) -> date:
    cursor = day + timedelta(days=1)
    for _ in range(366):
        if is_trading_day(cursor, holidays, special_sessions):
            return cursor
        cursor += timedelta(days=1)
    raise ValueError("no trading day within 366 days")


def trading_days_in_month(
    year: int, month: int, holidays: set[date], special_sessions: set[date]
) -> list[date]:
    _, last = cal.monthrange(year, month)
    days = [date(year, month, day_num) for day_num in range(1, last + 1)]
    return [day for day in days if is_trading_day(day, holidays, special_sessions)]
