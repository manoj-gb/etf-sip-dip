"""A dataset hash covers the rows a model is allowed to see. The same seed repeats."""

from datetime import date, timedelta
from decimal import Decimal

import pytest

from app.adapters.ml.artifacts import write_artifact
from app.adapters.ml.tabular import HgbModel, LogregModel
from app.application.ml.evaluate import evaluate_walk_forward
from app.domain.etf.stored import StoredBar
from app.domain.ml.dataset import Sample, build_dataset
from app.domain.ml.features import FeatureSpec
from app.domain.ml.train_spec import TrainSpec

_SPEC = FeatureSpec(
    version="v1",
    return_days=(1,),
    rsi_period=2,
    macd_fast=2,
    macd_slow=3,
    macd_signal=2,
    bollinger_period=2,
    bollinger_std=2.0,
    atr_period=2,
    sma_windows=(2,),
    week52_days=3,
    vol_windows=(2,),
    volume_z_window=2,
    relative_strength_days=1,
    min_history_days=3,
)


def _bars(closes: list[str]) -> list[StoredBar]:
    start = date(2024, 4, 1)
    bars = []
    for i, close in enumerate(closes):
        price = Decimal(close)
        volume = 100 + (i % 5) * 40
        bars.append(
            StoredBar(
                "NIFTYBEES",
                start + timedelta(days=i),
                price,
                price + 1,
                price - 1,
                price,
                price,
                volume,
                price * volume,
                "test",
            )
        )
    return bars


def _train_spec(seed: int, **overrides) -> TrainSpec:
    values = {
        "seed": seed,
        "threshold": 0.5,
        "max_depth": 3,
        "learning_rate": 0.1,
        "n_estimators": 8,
        "logreg_c": 1.0,
        "depth_grid": (3,),
        "calibration_days": 5,
        "embargo_days": 2,
    }
    values.update(overrides)
    return TrainSpec(**values)


def test_dataset_hash_matches_the_labelled_rows_and_ignores_nothing_inside_them() -> None:
    closes = [str(100 + i) for i in range(12)]
    first = build_dataset({"NIFTYBEES": _bars(closes)}, spec=_SPEC, horizon=1, threshold_pct=0)
    second = build_dataset({"NIFTYBEES": _bars(closes)}, spec=_SPEC, horizon=1, threshold_pct=0)
    assert first.content_hash == second.content_hash
    assert first.rows
    assert all(row.up is not None for row in first.rows)
    labelled = [row for row in first.rows if row.as_of == date(2024, 4, 5)]
    assert labelled
    bumped = closes[:]
    bumped[5] = str(Decimal(closes[5]) + 1)
    changed = build_dataset({"NIFTYBEES": _bars(bumped)}, spec=_SPEC, horizon=1, threshold_pct=0)
    assert changed.content_hash != first.content_hash


def test_multiclass_is_part_of_the_label_spec() -> None:
    closes = [str(100 + i) for i in range(12)]
    binary = build_dataset({"NIFTYBEES": _bars(closes)}, spec=_SPEC, horizon=1, threshold_pct=1)
    multi = build_dataset(
        {"NIFTYBEES": _bars(closes)}, spec=_SPEC, horizon=1, threshold_pct=1, multiclass=True
    )
    assert binary.label_spec["multiclass"] is False
    assert multi.label_spec["multiclass"] is True
    assert multi.content_hash != binary.content_hash


async def test_same_seed_reproduces_walk_forward_metrics(tmp_path) -> None:
    rows = []
    start = date(2021, 1, 1)
    for i in range(70):
        up = i % 4 != 0
        rows.append(
            Sample(
                "NIFTYBEES",
                start + timedelta(days=i),
                (("drop_vs_prev_close", 0.02 if up else -0.01), ("x", float(i % 5))),
                up,
                Decimal("0.01") if up else Decimal("-0.01"),
            )
        )
    dataset_rows = tuple(rows)

    async def _run(seed: int):
        return await evaluate_walk_forward(
            dataset_rows,
            {"hgb": lambda: HgbModel(_train_spec(seed)), "logreg": lambda: LogregModel(_train_spec(seed))},
            test_days=10,
            embargo_days=2,
            min_train_days=20,
            bins=5,
            bootstrap_samples=0,
            seed=seed,
            artifact_dir=tmp_path,
            min_drop_pct=1.0,
        )

    first = await _run(7)
    second = await _run(7)
    assert first["hgb"].pooled.accuracy == second["hgb"].pooled.accuracy
    assert first["hgb"].pooled.f1 == second["hgb"].pooled.f1
    assert first["hgb"].artifact_hash == second["hgb"].artifact_hash
    assert first["logreg"].pooled.brier == pytest.approx(second["logreg"].pooled.brier)
    assert first["hgb"].folds
    assert first["hgb"].folds[0].n_train >= 20


def test_a_walk_forward_artifact_does_not_replace_the_trained_model(container) -> None:
    container.ml.save_run({"model": "hgb", "kind": "train", "artifact_path": "train.joblib"})
    container.ml.save_run({"model": "hgb", "kind": "walk_forward", "artifact_path": "fold.joblib"})
    assert container.ml.latest_artifact("hgb") == "train.joblib"
    container.ml.save_run({"model": "logreg", "kind": "walk_forward", "artifact_path": "only-fold.joblib"})
    assert container.ml.latest_artifact("logreg") is None


def test_artifact_bytes_are_addressed_by_their_hash(tmp_path) -> None:
    path, digest = write_artifact(tmp_path, b"model-bytes")
    assert path.name == f"{digest}.joblib"
    assert path.read_bytes() == b"model-bytes"
    again, _ = write_artifact(tmp_path, b"model-bytes")
    assert again == path
