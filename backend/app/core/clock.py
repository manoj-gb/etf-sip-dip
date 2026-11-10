"""Injectable clocks. Storage and comparisons use UTC; schedules use IST."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

IST = ZoneInfo("Asia/Kolkata")


class SystemClock:
    def now_utc(self) -> datetime:
        return datetime.now(UTC)

    def now_ist(self) -> datetime:
        return self.now_utc().astimezone(IST)

    def today_ist(self):
        return self.now_ist().date()


class FakeClock:
    def __init__(self, now: datetime) -> None:
        if now.tzinfo is None:
            now = now.replace(tzinfo=UTC)
        self._now = now.astimezone(UTC)

    def now_utc(self) -> datetime:
        return self._now

    def now_ist(self) -> datetime:
        return self._now.astimezone(IST)

    def today_ist(self):
        return self.now_ist().date()

    def advance(self, seconds: float) -> None:
        self._now += timedelta(seconds=seconds)

    def set(self, now: datetime) -> None:
        if now.tzinfo is None:
            now = now.replace(tzinfo=UTC)
        self._now = now.astimezone(UTC)
