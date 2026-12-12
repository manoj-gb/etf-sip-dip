"""The boosting models and the ensemble fit on a short labelled series."""

from datetime import date, timedelta
from decimal import Decimal

import pytest

from app.adapters.ml.ensemble import EnsembleModel
from app.domain.ml.dataset import Sample
from app.domain.ml.train_spec import TrainSpec


def _samples() -> list[Sample]:
    start = date(2021, 1, 1)
    rows = []
    for index in range(40):
        rows.append(
            Sample(
                "NIFTYBEES",
                start + timedelta(days=index),
                (("x", float(index % 5)), ("drop_vs_prev_close", 0.02 if index % 3 == 0 else 0.0)),
                index % 3 != 0,
                Decimal("0.01") if index % 3 != 0 else Decimal("-0.01"),
            )
        )
    return rows


@pytest.mark.asyncio
async def test_ensemble_fits_and_predicts() -> None:
    spec = TrainSpec(
        seed=1,
        threshold=0.5,
        max_depth=2,
        learning_rate=0.1,
        n_estimators=4,
        logreg_c=1.0,
        depth_grid=(2,),
        calibration_days=8,
        embargo_days=2,
    )
    model = EnsembleModel(spec, {"logreg": 0.25, "hgb": 0.25, "xgb": 0.25, "lgbm": 0.25})
    artifact = model.fit(_samples())
    assert artifact.payload
    prediction = await model.predict({"x": 1.0, "drop_vs_prev_close": 0.0, "complete": True})
    assert prediction.abstain is False
    assert prediction.label in {"up", "down"}
    assert 0.0 <= prediction.p_up <= 1.0
