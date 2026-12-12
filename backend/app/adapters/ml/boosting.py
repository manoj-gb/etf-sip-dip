"""XGBoost and LightGBM. Both run on CPU and take the training seed."""

from __future__ import annotations

from lightgbm import LGBMClassifier
from xgboost import XGBClassifier

from app.adapters.ml.tabular import EstimatorModel
from app.domain.ml.train_spec import TrainSpec


def _xgb(spec: TrainSpec):
    def build(depth: int) -> XGBClassifier:
        return XGBClassifier(
            max_depth=depth,
            learning_rate=spec.learning_rate,
            n_estimators=spec.n_estimators,
            random_state=spec.seed,
            n_jobs=1,
            verbosity=0,
        )

    return build


def _lgbm(spec: TrainSpec):
    def build(depth: int) -> LGBMClassifier:
        return LGBMClassifier(
            max_depth=depth,
            learning_rate=spec.learning_rate,
            n_estimators=spec.n_estimators,
            random_state=spec.seed,
            n_jobs=1,
            verbose=-1,
        )

    return build


class XgbModel(EstimatorModel):
    def __init__(self, spec: TrainSpec) -> None:
        super().__init__("xgb", spec, _xgb(spec), uses_depth=True)


class LgbmModel(EstimatorModel):
    def __init__(self, spec: TrainSpec) -> None:
        super().__init__("lgbm", spec, _lgbm(spec), uses_depth=True)
