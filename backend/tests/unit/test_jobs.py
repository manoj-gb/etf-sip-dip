from datetime import UTC, datetime, time

from app.adapters.memory.repos import MemoryJobRepo
from app.adapters.notify.channels import RecordingNotifier
from app.application.calendar_service import TradingCalendar
from app.application.run_job import DatabaseUnavailable, run_job
from app.application.schedule import trigger_specs
from app.application.watcher import watch_config
from app.config.models import AppConfig
from app.core.clock import FakeClock


class _Config:
    def __init__(self, cfg: AppConfig, version: int = 1) -> None:
        self.cfg = cfg
        self.version = version

    async def effective(self) -> AppConfig:
        return self.cfg

    async def version_id(self) -> int:
        return self.version


def _cfg() -> AppConfig:
    return AppConfig()


async def test_holiday_skips_and_logs() -> None:
    clock = FakeClock(datetime(2026, 11, 10, 9, 30, tzinfo=UTC))
    calls: list[str] = []
    notifier = RecordingNotifier()

    async def handler(_ctx) -> None:
        calls.append("ran")

    result = await run_job(
        "decision_window",
        clock=clock,
        config_service=_Config(_cfg()),
        calendar=TradingCalendar({clock.today_ist()}, set()),
        jobs=MemoryJobRepo(),
        audit=_Audit(),
        notifier=notifier,
        handler=handler,
    )
    assert result == "skipped"
    assert calls == []


async def test_completed_job_does_not_run_again_and_crash_resume_does() -> None:
    clock = FakeClock(datetime(2026, 11, 10, 8, 0, tzinfo=UTC))
    jobs = MemoryJobRepo()
    calls: list[int] = []

    async def handler(ctx) -> None:
        calls.append(ctx.config_version)

    kwargs = dict(
        clock=clock,
        config_service=_Config(_cfg(), version=7),
        calendar=TradingCalendar(set(), set()),
        jobs=jobs,
        audit=_Audit(),
        notifier=RecordingNotifier(),
        handler=handler,
    )
    assert await run_job("pre_check", **kwargs) == "succeeded"
    assert await run_job("pre_check", **kwargs) == "already_ran"
    assert calls == [7]
    await jobs.try_start(
        name="reconcile",
        trading_date=clock.today_ist(),
        slot="",
        config_version=7,
        started_at=clock.now_utc(),
    )
    assert await run_job("reconcile", **kwargs) == "succeeded"
    assert calls == [7, 7]


async def test_missed_window_follows_config() -> None:
    late = FakeClock(datetime(2026, 11, 10, 12, 30, tzinfo=UTC))
    cfg = _cfg()
    cfg.schedule.missed_window = "skip"
    result = await run_job(
        "decision_window",
        clock=late,
        config_service=_Config(cfg),
        calendar=TradingCalendar(set(), set()),
        jobs=MemoryJobRepo(),
        audit=_Audit(),
        notifier=RecordingNotifier(),
        handler=_noop,
    )
    assert result == "skipped"
    cfg.schedule.missed_window = "run_late_until"
    cfg.schedule.run_late_until = time(18, 30)
    result = await run_job(
        "decision_window",
        clock=late,
        config_service=_Config(cfg),
        calendar=TradingCalendar(set(), set()),
        jobs=MemoryJobRepo(),
        audit=_Audit(),
        notifier=RecordingNotifier(),
        handler=_noop,
    )
    assert result == "succeeded"


async def test_job_keeps_the_config_captured_at_start() -> None:
    seen: list[int] = []
    config = _Config(_cfg(), version=3)

    async def handler(ctx) -> None:
        config.version = 9
        seen.append(ctx.config_version)

    await run_job(
        "eod_data",
        clock=FakeClock(datetime(2026, 11, 10, 8, 0, tzinfo=UTC)),
        config_service=config,
        calendar=TradingCalendar(set(), set()),
        jobs=MemoryJobRepo(),
        audit=_Audit(),
        notifier=RecordingNotifier(),
        handler=handler,
    )
    assert seen == [3]


async def test_database_failure_notifies_and_places_nothing() -> None:
    class Down:
        async def try_start(self, **_kwargs):
            raise ConnectionError("db down")

    notifier = RecordingNotifier()
    with pytest_raises():
        await run_job(
            "decision_window",
            clock=FakeClock(datetime(2026, 11, 10, 8, 0, tzinfo=UTC)),
            config_service=_Config(_cfg()),
            calendar=TradingCalendar(set(), set()),
            jobs=Down(),
            audit=_Audit(),
            notifier=notifier,
            handler=_noop,
        )
    assert notifier.messages


def pytest_raises():
    import pytest

    return pytest.raises(DatabaseUnavailable)


async def _noop(_ctx) -> None:
    return None


class _Audit:
    def __init__(self) -> None:
        self.events = []

    async def write(self, **kwargs) -> None:
        self.events.append(kwargs)


def test_trigger_specs_follow_schedule() -> None:
    cfg = _cfg()
    cfg.schedule.decision_window_start = time(15, 5)
    specs = {item["id"]: item for item in trigger_specs(cfg)}
    assert specs["decision_window"]["hour"] == 15
    assert specs["decision_window"]["minute"] == 5
    assert specs["retrain"]["day_of_week"] == "sun"


async def test_watcher_reregisters_when_version_changes() -> None:
    from app.adapters.memory.repos import MemoryConfigRepo
    from app.config.service import ConfigService
    from app.core.cache import TTLCache

    clock = FakeClock(datetime(2026, 11, 10, 4, 0, tzinfo=UTC))
    service = ConfigService("missing-config-dir", MemoryConfigRepo(), clock, TTLCache(10, clock))
    applied: list[time] = []

    async def sleep(_seconds: float) -> None:
        if not applied or applied[-1] != time(15, 5):
            await service.save(
                {"schedule": {"decision_window_start": "15:05"}},
                actor="owner",
                reason="shift",
            )

    def apply(cfg: AppConfig) -> None:
        applied.append(cfg.schedule.decision_window_start)

    await watch_config(service, apply, sleep, iterations=1)
    assert applied[-1] == time(15, 5)
