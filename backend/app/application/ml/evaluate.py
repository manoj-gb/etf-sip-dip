"""Fit each fold on the past only, then score the following test window."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np

from app.adapters.ml.artifacts import write_artifact
from app.domain.ml.dataset import Sample
from app.domain.ml.metrics import MetricSet, compute_metrics
from app.domain.ml.ports import Prediction
from app.domain.ml.walk_forward import walk_forward_folds


@dataclass
class FoldScore:
    test_start: str
    test_end: str
    n_train: int
    n_test: int
    metrics: MetricSet


@dataclass
class ModelResult:
    pooled: MetricSet
    artifact_hash: str | None
    artifact_path: str | None
    folds: list[FoldScore]


async def evaluate_walk_forward(
    rows: tuple[Sample, ...] | list[Sample],
    factories: dict,
    *,
    test_days: int,
    embargo_days: int,
    min_train_days: int,
    bins: int,
    bootstrap_samples: int,
    seed: int,
    artifact_dir: Path,
    min_drop_pct: float,
) -> dict[str, ModelResult]:
    del min_drop_pct
    samples = list(rows)
    folds = walk_forward_folds(
        [sample.as_of for sample in samples],
        test_days=test_days,
        embargo_days=embargo_days,
        min_train_days=min_train_days,
    )
    results: dict[str, ModelResult] = {}
    for key, factory in factories.items():
        results[key] = await _one_model(
            key,
            factory,
            samples,
            folds,
            bins=bins,
            bootstrap_samples=bootstrap_samples,
            seed=seed,
            artifact_dir=artifact_dir,
        )
    return results


async def _one_model(key, factory, samples, folds, *, bins, bootstrap_samples, seed, artifact_dir) -> ModelResult:
    fold_scores: list[FoldScore] = []
    pooled_actual: list[bool] = []
    pooled_probability: list[float] = []
    pooled_label: list[str] = []
    pooled_return: list[float] = []
    payload: bytes | None = None
    for fold in folds:
        train_dates = set(fold.train_dates)
        test_dates = set(fold.test_dates)
        train_rows = [sample for sample in samples if sample.as_of in train_dates]
        test_rows = [sample for sample in samples if sample.as_of in test_dates]
        model = factory()
        predictions = await _predict_fold(model, train_rows, test_rows)
        payload = getattr(model, "artifact_payload", None) or payload
        actual = [sample.up for sample in test_rows]
        returns = [float(sample.forward_return) for sample in test_rows]
        labels = [item.label for item in predictions]
        probabilities = [0.0 if item.p_up is None else item.p_up for item in predictions]
        metrics = _score(actual, probabilities, labels, returns, bins, bootstrap_samples, seed)
        fold_scores.append(
            FoldScore(
                test_start=fold.test_dates[0].isoformat(),
                test_end=fold.test_dates[-1].isoformat(),
                n_train=len(train_rows),
                n_test=len(test_rows),
                metrics=metrics,
            )
        )
        pooled_actual.extend(actual)
        pooled_probability.extend(probabilities)
        pooled_label.extend(labels)
        pooled_return.extend(returns)
    pooled = _score(pooled_actual, pooled_probability, pooled_label, pooled_return, bins, bootstrap_samples, seed)
    artifact_hash = None
    artifact_path = None
    if payload:
        path, artifact_hash = write_artifact(artifact_dir, payload)
        artifact_path = str(path)
    return ModelResult(pooled, artifact_hash, artifact_path, fold_scores)


async def _predict_fold(model, train_rows: list[Sample], test_rows: list[Sample]) -> list[Prediction]:
    if len({sample.up for sample in train_rows}) < 2:
        return [Prediction(None, "abstain", None, True) for _ in test_rows]
    model.fit(train_rows)
    predictions = []
    for sample in test_rows:
        features = dict(sample.features)
        features["complete"] = True
        predictions.append(await model.predict(features))
    return predictions


def _score(actual, probability, labels, returns, bins, bootstrap_samples, seed) -> MetricSet:
    if not actual:
        return compute_metrics(
            [],
            [],
            predicted=[],
            forward_returns=[],
            baseline_returns=[0.0],
            bins=bins,
            bootstrap_samples=0,
            rng=np.random.default_rng(seed),
        )
    return compute_metrics(
        actual,
        probability,
        predicted=labels,
        forward_returns=returns,
        baseline_returns=returns,
        bins=bins,
        bootstrap_samples=bootstrap_samples,
        rng=np.random.default_rng(seed),
    )
