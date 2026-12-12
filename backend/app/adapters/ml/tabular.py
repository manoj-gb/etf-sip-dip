"""Logistic regression and histogram gradient boosting. Trees take a seed."""

from __future__ import annotations

import io
from collections.abc import Sequence
from typing import Any

import joblib
import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss
from sklearn.pipeline import Pipeline

from app.domain.ml.dataset import Sample
from app.domain.ml.ports import Artifact, Prediction
from app.domain.ml.train_spec import TrainSpec


def columns_of(samples: list[Sample]) -> list[str]:
    names: set[str] = set()
    for sample in samples:
        names.update(key for key, _value in sample.features)
    return sorted(names)


def matrix(samples: list[Sample], columns: list[str]) -> tuple[np.ndarray, np.ndarray]:
    features = np.empty((len(samples), len(columns)), dtype=float)
    target = np.empty(len(samples), dtype=int)
    for row_index, sample in enumerate(samples):
        values = dict(sample.features)
        for column_index, name in enumerate(columns):
            value = values.get(name)
            features[row_index, column_index] = np.nan if value is None else float(value)
        target[row_index] = 1 if sample.up else 0
    return features, target


def dump_estimator(estimator: object, columns: list[str], threshold: float, depth: int | None) -> bytes:
    buffer = io.BytesIO()
    joblib.dump(
        {"estimator": estimator, "columns": columns, "threshold": threshold, "depth": depth},
        buffer,
    )
    return buffer.getvalue()


class EstimatorModel:
    def __init__(self, key: str, spec: TrainSpec, builder, *, uses_depth: bool) -> None:
        self.key = key
        self._spec = spec
        self._builder = builder
        self._uses_depth = uses_depth
        self._estimator: Any = None
        self._columns: list[str] = []
        self.artifact_payload: bytes | None = None
        self.chosen_depth: int | None = None

    def fit(self, rows: Sequence[Sample]) -> Artifact:
        samples = list(rows)
        depth = _choose_depth(self._builder, samples, self._spec) if self._uses_depth else None
        self.chosen_depth = depth
        self._columns = columns_of(samples)
        estimator = self._builder(depth if depth is not None else self._spec.max_depth)
        features, target = matrix(samples, self._columns)
        estimator.fit(features, target)
        self._estimator = estimator
        self.artifact_payload = dump_estimator(estimator, self._columns, self._spec.threshold, depth)
        return Artifact(self.key, self.artifact_payload)

    async def predict(self, features: dict) -> Prediction:
        if self._estimator is None or features.get("complete") is not True:
            return _abstain()
        row = _vector(features, self._columns)
        probability = float(self._estimator.predict_proba(row)[0, 1])
        return _from_probability(probability, self._spec.threshold)


def _abstain() -> Prediction:
    return Prediction(p_up=None, label="abstain", confidence=None, abstain=True)


def _from_probability(probability: float, threshold: float) -> Prediction:
    label = "up" if probability >= threshold else "down"
    return Prediction(
        p_up=probability,
        label=label,
        confidence=max(probability, 1.0 - probability),
        abstain=False,
    )


def _vector(features: dict, columns: list[str]) -> np.ndarray:
    row = np.empty((1, len(columns)), dtype=float)
    for index, name in enumerate(columns):
        value = features.get(name)
        row[0, index] = np.nan if value is None else float(value)
    return row


def _choose_depth(builder, samples: list[Sample], spec: TrainSpec) -> int:
    grid = spec.depth_grid or (spec.max_depth,)
    if len(grid) == 1:
        return grid[0]
    dates = sorted({sample.as_of for sample in samples})
    if len(dates) <= spec.calibration_days + spec.embargo_days + 15:
        return grid[0]
    fit_dates = set(dates[: len(dates) - spec.calibration_days - spec.embargo_days])
    val_dates = set(dates[-spec.calibration_days :])
    fit_rows = [sample for sample in samples if sample.as_of in fit_dates]
    val_rows = [sample for sample in samples if sample.as_of in val_dates]
    if len(fit_rows) < 15 or len({sample.up for sample in val_rows}) < 2:
        return grid[0]
    columns = columns_of(fit_rows)
    val_x, val_y = matrix(val_rows, columns)
    best_depth = grid[0]
    best_score = float("inf")
    for depth in grid:
        estimator = builder(depth)
        fit_x, fit_y = matrix(fit_rows, columns)
        if len(set(fit_y.tolist())) < 2:
            continue
        estimator.fit(fit_x, fit_y)
        score = float(brier_score_loss(val_y, estimator.predict_proba(val_x)[:, 1]))
        if score < best_score:
            best_score = score
            best_depth = depth
    return best_depth


def _hgb(spec: TrainSpec):
    def build(depth: int) -> HistGradientBoostingClassifier:
        return HistGradientBoostingClassifier(
            max_depth=depth,
            learning_rate=spec.learning_rate,
            max_iter=spec.n_estimators,
            random_state=spec.seed,
        )

    return build


def _logreg(spec: TrainSpec):
    def build(_depth: int) -> Pipeline:
        return Pipeline(
            [
                ("impute", SimpleImputer(strategy="median")),
                (
                    "clf",
                    LogisticRegression(alpha=1.0 / spec.logreg_c, random_state=spec.seed, max_iter=400),
                ),
            ]
        )

    return build


class HgbModel(EstimatorModel):
    def __init__(self, spec: TrainSpec) -> None:
        super().__init__("hgb", spec, _hgb(spec), uses_depth=True)


class LogregModel(EstimatorModel):
    def __init__(self, spec: TrainSpec) -> None:
        super().__init__("logreg", spec, _logreg(spec), uses_depth=False)
