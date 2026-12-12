"""Explain one stored prediction. Jev returns its state; fitted models return contributions."""

from __future__ import annotations

from pathlib import Path

import joblib

from app.adapters.ml.saved import probability_of
from app.adapters.ml.shap_view import shap_contributions
from app.domain.ml.explain import permute


async def explain_prediction(container, prediction_id: int) -> dict:
    row = container.ml.prediction(prediction_id)
    if row is None:
        raise KeyError(prediction_id)
    features = {
        name: float(value) for name, value in (row.get("features") or {}).items() if isinstance(value, (int, float))
    }
    if row["model"] == "jev":
        probabilities = (row.get("meta") or {}).get("probabilities") or {}
        return {
            "model": "jev",
            "method": "state",
            "contributions": [],
            "state": features,
            "probabilities": probabilities,
        }
    blob = _blob(container, row)
    if blob is None:
        return {
            "model": row["model"],
            "method": "unavailable",
            "contributions": [],
            "state": {},
            "probabilities": {},
        }
    cfg = await container.config.effective()
    contributions = None
    method = "permutation"
    if cfg.ml.explain_method == "auto":
        contributions = shap_contributions(blob, features, cfg.ml.explain_top_n)
        if contributions is not None:
            method = "shap"
    if contributions is None:
        contributions = permute(
            features,
            lambda item: _score(blob, item),
            _reference(container, row),
            cfg.ml.explain_top_n,
        )
    return {
        "model": row["model"],
        "method": method,
        "contributions": contributions,
        "state": {},
        "probabilities": {},
    }


def _blob(container, row: dict) -> dict | None:
    remembered = (row.get("meta") or {}).get("artifact_path")
    path = remembered or container.ml.latest_artifact(row["model"])
    if not path or not Path(path).is_file():
        return None
    loaded = joblib.load(path)
    return loaded if isinstance(loaded, dict) else None


def _score(blob: dict, features: dict) -> float:
    probability = probability_of(blob, features)
    return 0.0 if probability is None else probability


def _reference(container, row: dict) -> dict[str, float]:
    grouped: dict[str, list[float]] = {}
    for other in container.ml.list_predictions(model=row["model"]):
        if other["id"] == row["id"]:
            continue
        for name, value in (other.get("features") or {}).items():
            if isinstance(value, (int, float)):
                grouped.setdefault(name, []).append(float(value))
    return {name: _median(values) for name, values in grouped.items()}


def _median(values: list[float]) -> float:
    ordered = sorted(values)
    mid = len(ordered) // 2
    if len(ordered) % 2:
        return ordered[mid]
    return (ordered[mid - 1] + ordered[mid]) / 2
