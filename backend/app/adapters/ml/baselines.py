"""Always-buy and rule-dip baselines. Missing history abstains."""

from __future__ import annotations

from app.domain.ml.ports import Artifact, Prediction


def _abstain() -> Prediction:
    return Prediction(p_up=None, label="abstain", confidence=None, abstain=True)


class AlwaysBuyBaseline:
    def fit(self, dataset: object) -> Artifact:
        return Artifact("baseline_always")

    async def predict(self, features: dict) -> Prediction:
        if features.get("complete") is not True:
            return _abstain()
        return Prediction(p_up=1.0, label="up", confidence=1.0, abstain=False)


class RuleDipBaseline:
    def __init__(self, min_drop_pct: float) -> None:
        self._min_drop_pct = min_drop_pct

    def fit(self, dataset: object) -> Artifact:
        return Artifact("baseline_dip")

    async def predict(self, features: dict) -> Prediction:
        drop = features.get("drop_vs_prev_close")
        if features.get("complete") is not True or drop is None:
            return _abstain()
        if float(drop) * 100 >= self._min_drop_pct:
            return Prediction(p_up=1.0, label="up", confidence=1.0, abstain=False)
        return Prediction(p_up=0.0, label="down", confidence=1.0, abstain=False)
