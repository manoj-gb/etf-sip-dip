"""Turn stored predictions into promotion evidence, and apply a mode change."""

from __future__ import annotations

from datetime import date

import numpy as np

from app.domain.ml.metrics import compute_metrics
from app.domain.ml.promotion import Series, assess, should_demote


class PromotionDenied(Exception):
    def __init__(self, evidence: dict) -> None:
        self.evidence = evidence


async def evidence_for(container, key: str) -> dict:
    cfg = await container.config.effective()
    known = set(cfg.ml.enabled_models) | set(cfg.ml.mode_per_model)
    if key not in known:
        raise KeyError(key)
    metric = cfg.ml.promotion_metric
    bins = cfg.ml.calibration_bins
    baselines = {name: _series(container, name, metric, bins) for name in ("baseline_always", "baseline_dip")}
    return assess(
        model_key=key,
        model=_series(container, key, metric, bins),
        baselines=baselines,
        metric=metric,
        min_days=cfg.ml.promotion_min_days,
        min_samples=cfg.ml.promotion_min_samples,
        max_calibration_gap=cfg.ml.promotion_max_calibration_gap,
    )


async def set_mode(container, key: str, mode: str, *, reason: str, actor: str) -> dict:
    cfg = await container.config.effective()
    evidence = await evidence_for(container, key)
    if mode == "gating" and not evidence["eligible"]:
        raise PromotionDenied(evidence)
    previous = cfg.ml.mode_per_model.get(key, "shadow")
    await container.config.save(
        {"ml": {"mode_per_model": {key: mode}}},
        actor=actor,
        reason=reason or f"mode {mode}",
    )
    record = container.ml.add_promotion(
        {
            "model": key,
            "from_mode": previous,
            "to_mode": mode,
            "reason": reason,
            "evidence": evidence,
            "actor": actor,
            "created_at": container.clock.now_utc().isoformat(),
        }
    )
    await container.audit.write(
        actor=actor,
        event_type="ml.promotion",
        entity_type="model",
        entity_id=key,
        payload={"from_mode": previous, "to_mode": mode, "reason": reason, "evidence": evidence},
        config_version=await container.config.version_id(),
    )
    if mode != previous:
        await container.notifier.send("model_promotion", f"{key} moved from {previous} to {mode}: {reason}")
    return {"mode": mode, "evidence": evidence, "record_id": record["id"]}


async def demote_if_needed(container) -> list[str]:
    cfg = await container.config.effective()
    changed = []
    for key, mode in list(cfg.ml.mode_per_model.items()):
        if mode != "gating":
            continue
        evidence = await evidence_for(container, key)
        if not should_demote(
            mode,
            evidence,
            min_days=cfg.ml.promotion_min_days,
            min_samples=cfg.ml.promotion_min_samples,
        ):
            continue
        reason = "; ".join(evidence["reasons"]) or "no longer meets the promotion rule"
        await set_mode(container, key, "shadow", reason=reason, actor="auto")
        changed.append(key)
    return changed


def _series(container, key: str, metric: str, bins: int) -> Series:
    rows = [
        row
        for row in container.ml.list_predictions(model=key, resolved=True)
        if row["label"] in {"up", "down"} and row["p_up"] is not None and row["outcome"] is not None
    ]
    if not rows:
        return Series(0, 0, None, None)
    dates = [date.fromisoformat(row["as_of"]) for row in rows]
    metrics = compute_metrics(
        [bool(row["outcome"]["actual_up"]) for row in rows],
        [float(row["p_up"]) for row in rows],
        predicted=[row["label"] for row in rows],
        forward_returns=[float(row["outcome"]["forward_return"]) for row in rows],
        baseline_returns=[float(row["outcome"]["forward_return"]) for row in rows],
        bins=bins,
        bootstrap_samples=0,
        rng=np.random.default_rng(0),
    )
    gap = None
    if metrics.calibration:
        gap = max(abs(item.mean_predicted - item.fraction_positive) for item in metrics.calibration)
    value = getattr(metrics, metric, None)
    if not isinstance(value, float):
        value = None
    return Series(len(rows), (max(dates) - min(dates)).days, value, gap)
