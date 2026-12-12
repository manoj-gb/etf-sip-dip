"""Run one job once per trading date. A running job keeps the config it captured."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass

from app.application.schedule import missed, scheduled_time
from app.config.models import AppConfig
from app.core.ids import new_correlation_id


@dataclass
class JobContext:
    job_name: str
    config: AppConfig
    config_version: int | None
    correlation_id: object


class DatabaseUnavailable(Exception):
    pass


async def run_job(
    name: str,
    *,
    clock: object,
    config_service: object,
    calendar: object,
    jobs: object,
    audit: object,
    notifier: object,
    handler: Callable[[JobContext], Awaitable[None]],
    slot: str = "",
) -> str:
    try:
        cfg = await config_service.effective()
        version = await config_service.version_id()
    except Exception as exc:
        await notifier.send("error", f"{name} failed before start: {exc}")
        raise DatabaseUnavailable(str(exc)) from exc
    version_id = version or None
    today = clock.today_ist()
    now = clock.now_ist()
    correlation = new_correlation_id()

    async def skipped(reason: str) -> str:
        try:
            record = await jobs.try_start(
                name=name,
                trading_date=today,
                slot=slot,
                config_version=version_id,
                started_at=clock.now_utc(),
            )
        except Exception as exc:
            await notifier.send("error", f"{name} failed: {type(exc).__name__}")
            raise DatabaseUnavailable(str(exc)) from exc
        if record is None:
            return "already_ran"
        await jobs.finish(record.id, "skipped", clock.now_utc(), {"reason": reason})
        await audit.write(
            actor="system",
            event_type="job.skipped",
            entity_type="job",
            entity_id=name,
            payload={"reason": reason},
            config_version=version_id,
            correlation_id=correlation,
        )
        return "skipped"

    if name in cfg.schedule.calendar_jobs:
        if not calendar.verified:
            await notifier.send("error", f"{name} skipped: no NSE holiday data for this year")
            return await skipped("calendar_unavailable")
        if not calendar.is_trading_day(today):
            return await skipped("holiday")
    scheduled = scheduled_time(name, cfg)
    if scheduled is not None and missed(now, scheduled, cfg):
        return await skipped("missed_window")

    try:
        record = await jobs.try_start(
            name=name,
            trading_date=today,
            slot=slot,
            config_version=version_id,
            started_at=clock.now_utc(),
        )
    except Exception as exc:
        await notifier.send("error", f"{name} failed: {type(exc).__name__}")
        raise DatabaseUnavailable(str(exc)) from exc
    if record is None:
        return "already_ran"
    await audit.write(
        actor="system",
        event_type="job.started",
        entity_type="job",
        entity_id=name,
        payload={},
        config_version=version_id,
        correlation_id=correlation,
    )
    context = JobContext(name, cfg, version_id, correlation)
    try:
        await handler(context)
    except Exception as exc:
        await jobs.finish(record.id, "failed", clock.now_utc(), {"error": type(exc).__name__})
        await audit.write(
            actor="system",
            event_type="job.failed",
            entity_type="job",
            entity_id=name,
            payload={"error": type(exc).__name__},
            config_version=version_id,
            correlation_id=correlation,
        )
        await notifier.send("error", f"{name} failed")
        raise
    await jobs.finish(record.id, "succeeded", clock.now_utc(), {})
    await audit.write(
        actor="system",
        event_type="job.succeeded",
        entity_type="job",
        entity_id=name,
        payload={},
        config_version=version_id,
        correlation_id=correlation,
    )
    return "succeeded"
