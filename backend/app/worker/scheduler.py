"""Register cron triggers from the current config."""

from __future__ import annotations

from app.application.schedule import trigger_specs


def register_jobs(scheduler: object, cfg: object, runner: object) -> None:
    for spec in trigger_specs(cfg):
        scheduler.add_job(
            runner,
            "cron",
            id=str(spec["id"]),
            hour=spec["hour"],
            minute=spec["minute"],
            day_of_week=spec["day_of_week"],
            timezone=cfg.market.timezone,
            args=[spec["id"]],
            replace_existing=True,
        )
