"""Worker entrypoint. Only the advisory-lock leader registers jobs."""

from __future__ import annotations

import asyncio

from apscheduler.schedulers.asyncio import AsyncIOScheduler

from app.application.container import build_container
from app.application.leader import MemoryLeaderLock, run_if_leader
from app.application.run_job import run_job
from app.worker.scheduler import register_jobs


async def _execute(container: object, name: str) -> str:
    calendar = await container.calendar.snapshot()

    async def handler(_ctx: object) -> None:
        from app.application.calendar_jobs import run_scheduled as run_calendar
        from app.application.etf.jobs import run_scheduled as run_etf
        from app.application.ml.jobs import run_scheduled as run_ml
        from app.application.sip.jobs import run_scheduled as run_sip

        await run_calendar(container, name)
        await run_etf(container, name)
        await run_sip(container, name)
        await run_ml(container, name)

    return await run_job(
        name,
        clock=container.clock,
        config_service=container.config,
        calendar=calendar,
        jobs=container.jobs,
        audit=container.audit,
        notifier=container.notifier,
        handler=handler,
    )


async def serve() -> None:
    container = build_container()
    cfg = await container.config.effective()
    if container.settings.storage == "postgres":
        from app.adapters.db.repos import PgLeaderLock

        lock = PgLeaderLock(container.engine, cfg.worker.leader_lock_key)
    else:
        lock = MemoryLeaderLock()

    await container.calendar.snapshot()  # fetches NSE holidays now if the database has none for this year
    scheduler = AsyncIOScheduler()

    async def runner(name: str) -> None:
        await _execute(container, name)

    async def start() -> None:
        container.scheduler.leader = True
        register_jobs(scheduler, cfg, runner)
        scheduler.start()
        container.scheduler.running = True

    leading = await run_if_leader(lock, start)
    if not leading:
        container.scheduler.leader = False
        while True:
            await asyncio.sleep(cfg.schedule.config_poll_sec)

    seen = await container.config.version_id()
    try:
        while True:
            current = await container.config.effective()
            await asyncio.sleep(current.schedule.config_poll_sec)
            version = await container.config.version_id()
            if version != seen:
                seen = version
                register_jobs(scheduler, await container.config.effective(), runner)
    finally:
        await container.batches.shutdown()
        scheduler.shutdown(wait=False)
        if hasattr(lock, "release"):
            await lock.release()


def main() -> None:
    asyncio.run(serve())


if __name__ == "__main__":
    main()
