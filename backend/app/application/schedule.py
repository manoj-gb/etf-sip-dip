"""Job clocks. Times come from config; the zone is market.timezone (IST)."""

from __future__ import annotations

from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

from app.config.models import AppConfig

DAILY_JOBS: tuple[str, ...] = (
    "calendar_sync",
    "token_refresh",
    "pre_check",
    "decision_window",
    "order_cutoff",
    "reconcile",
    "eod_data",
    "outcome_labelling",
    "metrics_refresh",
)
WEEKDAYS = {"mon": 0, "tue": 1, "wed": 2, "thu": 3, "fri": 4, "sat": 5, "sun": 6}


def scheduled_time(name: str, cfg: AppConfig) -> time | None:
    schedule = cfg.schedule
    mapping = {
        "calendar_sync": schedule.calendar_sync,
        "token_refresh": schedule.token_refresh,
        "pre_check": schedule.pre_check,
        "decision_window": schedule.decision_window_start,
        "order_cutoff": schedule.order_cutoff,
        "reconcile": schedule.reconcile,
        "eod_data": schedule.eod_data,
        "outcome_labelling": schedule.outcome_labelling,
        "metrics_refresh": schedule.metrics_refresh,
    }
    return mapping.get(name)


def parse_retrain(value: str) -> tuple[str, time]:
    day_name, hhmm = value.lower().split()
    hour, minute = hhmm.split(":")
    if day_name not in WEEKDAYS:
        raise ValueError(f"unknown retrain day {day_name}")
    return day_name, time(int(hour), int(minute))


def missed(now_ist: datetime, scheduled: time, cfg: AppConfig) -> bool:
    if now_ist.time() <= scheduled:
        return False
    if cfg.schedule.missed_window == "run_late_until":
        return now_ist.time() > cfg.schedule.run_late_until
    return True


def _zone(cfg: AppConfig) -> ZoneInfo:
    return ZoneInfo(cfg.market.timezone)


def next_daily_run(now_ist: datetime, scheduled: time, cfg: AppConfig) -> datetime:
    zone = _zone(cfg)
    candidate = datetime.combine(now_ist.date(), scheduled, tzinfo=zone)
    if candidate <= now_ist:
        candidate += timedelta(days=1)
    return candidate.astimezone(now_ist.tzinfo)


def next_retrain(now_ist: datetime, cfg: AppConfig) -> datetime:
    day_name, scheduled = parse_retrain(cfg.schedule.retrain)
    zone = _zone(cfg)
    target = WEEKDAYS[day_name]
    days = (target - now_ist.weekday()) % 7
    candidate = datetime.combine(now_ist.date(), scheduled, tzinfo=zone) + timedelta(days=days)
    if candidate <= now_ist:
        candidate += timedelta(days=7)
    return candidate


def trigger_specs(cfg: AppConfig) -> list[dict[str, object]]:
    specs = []
    for name in DAILY_JOBS:
        scheduled = scheduled_time(name, cfg)
        assert scheduled is not None
        specs.append({"id": name, "hour": scheduled.hour, "minute": scheduled.minute, "day_of_week": "*"})
    day_name, scheduled = parse_retrain(cfg.schedule.retrain)
    specs.append(
        {"id": "retrain", "hour": scheduled.hour, "minute": scheduled.minute, "day_of_week": day_name}
    )
    return specs
