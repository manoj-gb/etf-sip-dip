"""Trading calendar. NSE holidays are fetched, stored in the database, and read from there.

If the current year has no stored holidays the calendar is `verified=False`; trading jobs then skip
and alert instead of assuming the market is open (ADR-006).
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from datetime import date, datetime

import structlog

from app.config.models import MarketConfig
from app.domain.calendar import is_trading_day, next_trading_day, trading_days_in_month

log = structlog.get_logger(__name__)

HolidayFetcher = Callable[[MarketConfig, float], Awaitable[dict[date, str]]]


class TradingCalendar:
    def __init__(self, holidays: set[date], special_sessions: set[date], verified: bool = True) -> None:
        self.holidays = holidays
        self.special_sessions = special_sessions
        self.verified = verified

    def is_trading_day(self, day: date) -> bool:
        return is_trading_day(day, self.holidays, self.special_sessions)

    def next_trading_day(self, day: date) -> date:
        return next_trading_day(day, self.holidays, self.special_sessions)

    def trading_days_in_month(self, year: int, month: int) -> list[date]:
        return trading_days_in_month(year, month, self.holidays, self.special_sessions)


class CalendarService:
    def __init__(
        self, config_service: object, repo: object, fetcher: HolidayFetcher, cache: object, clock: object
    ) -> None:
        self._config = config_service
        self._repo = repo
        self._fetcher = fetcher
        self._cache = cache
        self._clock = clock
        self._last_attempt: datetime | None = None

    async def sync(self) -> int:
        """Fetch from NSE and store. Raises on any failure so the caller can report it."""
        cfg = await self._config.effective()
        self._last_attempt = self._clock.now_utc()
        holidays = await self._fetcher(cfg.market, cfg.resilience.timeout_sec.default)
        await self._repo.replace(holidays)
        self._cache.invalidate()
        return len(holidays)

    async def snapshot(self) -> TradingCalendar:
        version = await self._config.version_id()
        cache_key = f"calendar:{version}"
        cached = self._cache.get(cache_key)
        if isinstance(cached, TradingCalendar):
            return cached
        cfg = await self._config.effective()
        holidays, synced_years = await self._repo.load()
        year = self._clock.today_ist().year
        if year not in synced_years and self._retry_due(cfg):
            try:
                await self.sync()
                holidays, synced_years = await self._repo.load()
            except Exception as exc:
                log.error("calendar_sync_failed", error=type(exc).__name__, detail=str(exc))
        verified = year in synced_years
        holidays = holidays | set(cfg.market.holiday_overrides)
        special = {session.date for session in cfg.market.special_sessions}
        calendar = TradingCalendar(holidays, special, verified)
        if verified:
            self._cache.ttl_sec = cfg.cache.ttl_calendar_sec
            self._cache.set(cache_key, calendar)
        return calendar

    def _retry_due(self, cfg: object) -> bool:
        if self._last_attempt is None:
            return True
        waited = (self._clock.now_utc() - self._last_attempt).total_seconds()
        return waited >= cfg.market.holiday_retry_sec
