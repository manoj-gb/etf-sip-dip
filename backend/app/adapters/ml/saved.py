"""Predict from a saved artifact without fitting again."""

from __future__ import annotations

import numpy as np

from app.domain.ml.ports import Prediction


class SavedModel:
    def __init__(self, blob: dict) -> None:
        self._blob = blob

    async def predict(self, features: dict) -> Prediction:
        if features.get("complete") is not True:
            return _abstain()
        if "estimator" in self._blob:
            probability = _probability(self._blob["estimator"], features, self._blob["columns"])
            return _from_probability(probability, float(self._blob["threshold"]))
        if "members" in self._blob and self._blob["members"]:
            return _ensemble(self._blob, features)
        return _abstain()


def _ensemble(blob: dict, features: dict) -> Prediction:
    weighted = 0.0
    weight_sum = 0.0
    columns = blob["columns"]
    for key, estimator in blob["members"].items():
        probability = _probability(estimator, features, columns)
        calibrator = blob["calibrators"].get(key)
        if calibrator is not None:
            probability = float(calibrator.predict([probability])[0])
        weight = float(blob["weights"].get(key, 0.0))
        weighted += probability * weight
        weight_sum += weight
    if weight_sum == 0:
        return _abstain()
    return _from_probability(weighted / weight_sum, float(blob["threshold"]))


def probability_of(blob: dict, features: dict) -> float | None:
    if "estimator" in blob:
        return _probability(blob["estimator"], features, blob["columns"])
    if not blob.get("members"):
        return None
    weighted = 0.0
    weight_sum = 0.0
    columns = blob["columns"]
    for key, estimator in blob["members"].items():
        probability = _probability(estimator, features, columns)
        calibrator = blob["calibrators"].get(key)
        if calibrator is not None:
            probability = float(calibrator.predict([probability])[0])
        weight = float(blob["weights"].get(key, 0.0))
        weighted += probability * weight
        weight_sum += weight
    if weight_sum == 0:
        return None
    return weighted / weight_sum


def _probability(estimator, features: dict, columns: list[str]) -> float:
    row = np.empty((1, len(columns)), dtype=float)
    for index, name in enumerate(columns):
        value = features.get(name)
        row[0, index] = np.nan if value is None else float(value)
    return float(estimator.predict_proba(row)[0, 1])


def _from_probability(probability: float, threshold: float) -> Prediction:
    label = "up" if probability >= threshold else "down"
    return Prediction(
        p_up=probability,
        label=label,
        confidence=max(probability, 1.0 - probability),
        abstain=False,
    )


def _abstain() -> Prediction:
    return Prediction(p_up=None, label="abstain", confidence=None, abstain=True)
