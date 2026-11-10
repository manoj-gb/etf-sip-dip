"""NSE holidays with a file fallback. Overrides and special sessions come from config."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import httpx

from app.domain.calendar import is_trading_day, next_trading_day, trading_days_in_month


class TradingCalendar:
    def __init__(self, holidays: set[date], special_sessions: set[date]) -> None:
        self.holidays = holidays
        self.special_sessions = special_sessions

    def is_trading_day(self, day: date) -> bool:
        return is_trading_day(day, self.holidays, self.special_sessions)

    def next_trading_day(self, day: date) -> date:
        return next_trading_day(day, self.holidays, self.special_sessions)

    def trading_days_in_month(self, year: int, month: int) -> list[date]:
        return trading_days_in_month(year, month, self.holidays, self.special_sessions)


def read_holiday_file(path: Path) -> set[date]:
    if not path.exists():
        return set()
    payload = json.loads(path.read_text(encoding="utf-8"))
    return _dates_from(payload)


def _dates_from(payload: object) -> set[date]:
    found: set[date] = set()
    if isinstance(payload, list):
        for item in payload:
            found |= _dates_from(item)
        return found
    if isinstance(payload, str):
        try:
            found.add(date.fromisoformat(payload[:10]))
        except ValueError:
            return found
        return found
    if isinstance(payload, dict):
        for key in ("tradingDate", "date", "holidayDate"):
            if key in payload and isinstance(payload[key], str):
                found |= _dates_from(payload[key])
        for value in payload.values():
            if isinstance(value, list | dict):
                found |= _dates_from(value)
    return found


class CalendarService:
    def __init__(self, config_service: object, config_dir: str, cache: object) -> None:
        self._config = config_service
        self._dir = Path(config_dir)
        self._cache = cache

    async def snapshot(self) -> TradingCalendar:
        version = await self._config.version_id()
        cache_key = f"calendar:{version}"
        cached = self._cache.get(cache_key)
        if isinstance(cached, TradingCalendar):
            return cached
        cfg = await self._config.effective()
        holidays = await self._load_holidays(cfg)
        holidays.update(cfg.market.holiday_overrides)
        special = {session.date for session in cfg.market.special_sessions}
        calendar = TradingCalendar(holidays, special)
        self._cache.ttl_sec = cfg.cache.ttl_calendar_sec
        self._cache.set(cache_key, calendar)
        return calendar

    async def _load_holidays(self, cfg: object) -> set[date]:
        path = Path(cfg.market.holiday_file)
        if not path.is_absolute():
            path = self._dir / path
        fallback = read_holiday_file(path)
        if cfg.market.holiday_source == "file":
            return fallback
        timeout = cfg.resilience.timeout_sec.default
        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                response = await client.get(cfg.market.holiday_url)
                response.raise_for_status()
                parsed = _dates_from(response.json())
        except Exception:
            return fallback
        return parsed or fallback
