"""Holidays come from NSE, are stored in the database, and fail safe when unknown."""

from datetime import UTC, date, datetime

import pytest

from app.adapters.data.nse_holidays import parse_nse_holidays
from app.adapters.memory.calendar import MemoryCalendarRepo
from app.adapters.memory.repos import MemoryJobRepo
from app.adapters.notify.channels import RecordingNotifier
from app.application.calendar_service import CalendarService, TradingCalendar
from app.application.run_job import run_job
from app.config.models import AppConfig
from app.core.cache import TTLCache
from app.core.clock import FakeClock

PAYLOAD = {
    "CM": [
        {"tradingDate": "26-Jan-2026", "weekDay": "Monday", "description": "Republic Day"},
        {"tradingDate": "15-Aug-2026", "weekDay": "Saturday", "description": "Independence Day"},
    ],
    "FO": [{"tradingDate": "01-Jan-2026", "description": "Other segment"}],
}


class _Config:
    def __init__(self) -> None:
        self.cfg = AppConfig()

    async def effective(self) -> AppConfig:
        return self.cfg

    async def version_id(self) -> int:
        return 1


class _Fetcher:
    def __init__(self, result=None, error: Exception | None = None) -> None:
        self.result = result or {}
        self.error = error
        self.calls = 0

    async def __call__(self, market, timeout_sec) -> dict:
        self.calls += 1
        if self.error:
            raise self.error
        return self.result


def _service(fetcher: _Fetcher):
    clock = FakeClock(datetime(2026, 11, 10, 9, 0, tzinfo=UTC))
    service = CalendarService(_Config(), MemoryCalendarRepo(), fetcher, TTLCache(3600, clock), clock)
    return service, clock


def test_parse_reads_nse_date_format_for_the_configured_segment() -> None:
    parsed = parse_nse_holidays(PAYLOAD, "CM")
    assert parsed == {date(2026, 1, 26): "Republic Day", date(2026, 8, 15): "Independence Day"}


def test_parse_rejects_missing_or_empty_segment() -> None:
    with pytest.raises(ValueError):
        parse_nse_holidays(PAYLOAD, "XX")
    with pytest.raises(ValueError):
        parse_nse_holidays({"CM": []}, "CM")


async def test_first_snapshot_fetches_and_stores_holidays() -> None:
    fetcher = _Fetcher({date(2026, 11, 12): "Diwali"})
    service, _clock = _service(fetcher)
    calendar = await service.snapshot()
    assert calendar.verified is True
    assert calendar.is_trading_day(date(2026, 11, 12)) is False
    assert calendar.is_trading_day(date(2026, 11, 10)) is True
    await service.snapshot()
    assert fetcher.calls == 1


async def test_failed_fetch_leaves_calendar_unverified_and_retries_only_after_the_wait() -> None:
    fetcher = _Fetcher(error=RuntimeError("blocked"))
    service, clock = _service(fetcher)
    assert (await service.snapshot()).verified is False
    assert (await service.snapshot()).verified is False
    assert fetcher.calls == 1
    clock.advance(seconds=AppConfig().market.holiday_retry_sec + 1)
    await service.snapshot()
    assert fetcher.calls == 2


async def test_sync_raises_so_the_job_is_reported_failed() -> None:
    service, _clock = _service(_Fetcher(error=RuntimeError("blocked")))
    with pytest.raises(RuntimeError):
        await service.sync()


async def test_unverified_calendar_skips_trading_jobs_and_alerts() -> None:
    clock = FakeClock(datetime(2026, 11, 10, 9, 30, tzinfo=UTC))
    notifier = RecordingNotifier()
    ran: list[str] = []

    async def handler(_ctx) -> None:
        ran.append("ran")

    class _Audit:
        async def write(self, **_kwargs) -> None:
            return None

    result = await run_job(
        "pre_check",
        clock=clock,
        config_service=_Config(),
        calendar=TradingCalendar(set(), set(), verified=False),
        jobs=MemoryJobRepo(),
        audit=_Audit(),
        notifier=notifier,
        handler=handler,
    )
    assert result == "skipped"
    assert ran == []
    assert notifier.messages
