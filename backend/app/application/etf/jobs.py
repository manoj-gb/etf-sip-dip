"""Scheduled universe refresh and metric recompute."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from pathlib import Path

from app.application.etf.compute import compute_all
from app.application.etf.files import load_directory
from app.application.etf.ingest import SourceNotConfigured, apply_batch
from app.domain.etf.stored import IngestRun


async def run_eod(repo: object, *, clock: object, cfg: object, notifier: object, config_dir: str) -> str:
    started = clock.now_utc()
    today = clock.today_ist()
    data_dir = cfg.screener.data_dir.strip()
    path = None if not data_dir else _path(config_dir, data_dir)
    try:
        if path is None:
            raise SourceNotConfigured("data_dir")
        batch = load_directory(path)
    except SourceNotConfigured:
        await _record(repo, "eod_data", today, "skipped", 0, "source_not_configured", started, clock.now_utc())
        return "skipped"
    except Exception as exc:
        await _record(repo, "eod_data", today, "failed", 0, type(exc).__name__, started, clock.now_utc())
        await notifier.send("error", f"eod_data failed: {type(exc).__name__}")
        raise
    count = await apply_batch(repo, batch)
    await _record(repo, "eod_data", today, "succeeded", count, None, started, clock.now_utc())
    return "succeeded"


async def run_metrics(repo: object, *, clock: object, cfg: object) -> int:
    started = clock.now_utc()
    today = clock.today_ist()
    try:
        count = await compute_all(
            repo,
            risk_free_annual=Decimal(cfg.screener.risk_free_rate),
            trading_days_per_year=cfg.screener.trading_days_per_year,
            benchmark_name=cfg.screener.benchmark_index,
            today=today,
            dip_frequency_method=cfg.screener.dip_frequency_method,
        )
    except Exception as exc:
        await _record(repo, "metrics_refresh", today, "failed", 0, type(exc).__name__, started, clock.now_utc())
        raise
    await _record(repo, "metrics_refresh", today, "succeeded", count, None, started, clock.now_utc())
    return count


async def run_scheduled(container: object, name: str) -> None:
    if name not in {"eod_data", "metrics_refresh"}:
        return
    cfg = await container.config.effective()
    if name == "eod_data":
        await run_eod(
            container.universe,
            clock=container.clock,
            cfg=cfg,
            notifier=container.notifier,
            config_dir=container.settings.config_dir,
        )
        return
    await run_metrics(container.universe, clock=container.clock, cfg=cfg)


def _path(config_dir: str, data_dir: str) -> Path:
    path = Path(data_dir)
    if not path.is_absolute():
        path = Path(config_dir) / path
    return path


async def _record(
    repo,
    source: str,
    trading_date,
    status: str,
    rows: int,
    error: str | None,
    started: datetime,
    finished: datetime,
) -> None:
    await repo.add_ingest(
        IngestRun(
            id=0,
            source=source,
            trading_date=trading_date,
            status=status,
            rows=rows,
            error=error,
            started_at=started,
            finished_at=finished,
        )
    )
