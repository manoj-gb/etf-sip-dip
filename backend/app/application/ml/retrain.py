"""Weekly train on the bars already stored, then flag features whose distribution moved."""

from __future__ import annotations

from datetime import date, timedelta

from app.application.ml.runs import RunError, start_run
from app.domain.ml.drift import drift_report


async def retrain(container) -> int:
    cfg = await container.config.effective()
    try:
        runs = await start_run(
            container.universe,
            container.ml,
            cfg,
            models=[],
            kind="train",
            seed=None,
            config_dir=container.settings.config_dir,
        )
    except RunError:
        await container.notifier.send("error", "retrain skipped: not enough labelled history")
        runs = []
    reference, current = _windows(
        container.ml.list_predictions(),
        container.clock.today_ist(),
        cfg.ml.psi_recent_days,
        cfg.ml.psi_reference_days,
    )
    flags = drift_report(reference, current, bins=cfg.ml.psi_bins, alert=cfg.ml.psi_alert)
    container.ml.save_drift(flags, container.clock.today_ist().isoformat())
    if flags:
        names = ", ".join(flag["feature"] for flag in flags)
        await container.notifier.send("model_drift", f"feature drift: {names}")
        await container.audit.write(
            actor="system",
            event_type="ml.drift",
            entity_type="model",
            entity_id="features",
            payload={"flags": flags},
            config_version=await container.config.version_id(),
        )
    return len(runs)


def _windows(rows: list[dict], today: date, recent_days: int, reference_days: int) -> tuple[dict, dict]:
    current_from = today - timedelta(days=recent_days)
    reference_from = current_from - timedelta(days=reference_days)
    reference: dict[str, list[float]] = {}
    current: dict[str, list[float]] = {}
    for row in rows:
        as_of = date.fromisoformat(row["as_of"])
        if as_of >= current_from:
            target = current
        elif as_of >= reference_from:
            target = reference
        else:
            continue
        for name, value in (row.get("features") or {}).items():
            if isinstance(value, (int, float)) and value == value:
                target.setdefault(name, []).append(float(value))
    return reference, current
