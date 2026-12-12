"""Average of calibrated member probabilities. Calibration uses only the train fold."""

from __future__ import annotations

import io
from collections.abc import Sequence

import joblib
import numpy as np
from sklearn.isotonic import IsotonicRegression

from app.adapters.ml.boosting import LgbmModel, XgbModel
from app.adapters.ml.tabular import EstimatorModel, HgbModel, LogregModel, columns_of, matrix
from app.domain.ml.dataset import Sample
from app.domain.ml.ports import Artifact, Prediction
from app.domain.ml.train_spec import TrainSpec


class EnsembleModel:
    def __init__(self, spec: TrainSpec, weights: dict[str, float]) -> None:
        self.key = "ensemble"
        self._spec = spec
        self._weights = weights
        self._members: dict[str, EstimatorModel] = {}
        self._calibrators: dict[str, IsotonicRegression] = {}
        self._columns: list[str] = []
        self.artifact_payload: bytes | None = None
        self.chosen_depth: int | None = None

    def fit(self, rows: Sequence[Sample]) -> Artifact:
        samples = list(rows)
        fit_rows, cal_rows = _split(samples, self._spec.calibration_days, self._spec.embargo_days)
        self._columns = columns_of(fit_rows)
        members: dict[str, EstimatorModel] = {
            "logreg": LogregModel(self._spec),
            "hgb": HgbModel(self._spec),
            "xgb": XgbModel(self._spec),
            "lgbm": LgbmModel(self._spec),
        }
        fitted: dict[str, EstimatorModel] = {}
        for key, model in members.items():
            if len({sample.up for sample in fit_rows}) < 2:
                continue
            model.fit(fit_rows)
            fitted[key] = model
        self._members = fitted
        self.chosen_depth = fitted["hgb"].chosen_depth if "hgb" in fitted else None
        self._calibrators = _calibrate(fitted, cal_rows, self._columns)
        payload = _dump(self)
        self.artifact_payload = payload
        return Artifact(self.key, payload)

    async def predict(self, features: dict) -> Prediction:
        if not self._members or features.get("complete") is not True:
            return Prediction(p_up=None, label="abstain", confidence=None, abstain=True)
        row = _one_row(features, self._columns)
        weighted = 0.0
        weight_sum = 0.0
        for key, model in self._members.items():
            probability = float(model._estimator.predict_proba(row)[0, 1])
            calibrator = self._calibrators.get(key)
            if calibrator is not None:
                probability = float(calibrator.predict([probability])[0])
            weight = self._weights.get(key, 0.0)
            weighted += probability * weight
            weight_sum += weight
        if weight_sum == 0:
            return Prediction(p_up=None, label="abstain", confidence=None, abstain=True)
        probability = weighted / weight_sum
        label = "up" if probability >= self._spec.threshold else "down"
        return Prediction(
            p_up=probability,
            label=label,
            confidence=max(probability, 1.0 - probability),
            abstain=False,
        )


def _split(samples: list[Sample], calibration_days: int, embargo_days: int) -> tuple[list[Sample], list[Sample]]:
    dates = sorted({sample.as_of for sample in samples})
    if calibration_days < 1 or len(dates) < calibration_days + embargo_days + 15:
        return samples, []
    fit_dates = set(dates[: len(dates) - calibration_days - embargo_days])
    cal_dates = set(dates[-calibration_days:])
    fit_rows = [sample for sample in samples if sample.as_of in fit_dates]
    cal_rows = [sample for sample in samples if sample.as_of in cal_dates]
    if len(fit_rows) < 15 or len(cal_rows) < 8:
        return samples, []
    return fit_rows, cal_rows


def _calibrate(members: dict, cal_rows: list[Sample], columns: list[str]) -> dict[str, IsotonicRegression]:
    if len(cal_rows) < 8 or len({sample.up for sample in cal_rows}) < 2:
        return {}
    features, target = matrix(cal_rows, columns)
    fitted: dict[str, IsotonicRegression] = {}
    for key, model in members.items():
        probability = model._estimator.predict_proba(features)[:, 1]
        calibrator = IsotonicRegression(out_of_bounds="clip", y_min=0.0, y_max=1.0)
        calibrator.fit(probability, target)
        fitted[key] = calibrator
    return fitted


def _one_row(features: dict, columns: list[str]) -> np.ndarray:
    row = np.empty((1, len(columns)), dtype=float)
    for index, name in enumerate(columns):
        value = features.get(name)
        row[0, index] = np.nan if value is None else float(value)
    return row


def _dump(model: EnsembleModel) -> bytes:
    buffer = io.BytesIO()
    joblib.dump(
        {
            "members": {key: member._estimator for key, member in model._members.items()},
            "calibrators": model._calibrators,
            "columns": model._columns,
            "weights": model._weights,
            "threshold": model._spec.threshold,
        },
        buffer,
    )
    return buffer.getvalue()
