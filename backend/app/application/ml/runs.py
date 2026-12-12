"""Build a dataset from stored bars and score the requested models."""

from __future__ import annotations

from pathlib import Path

from app.adapters.data.saved_series import read_close_series, read_flow_series, resolve_file
from app.adapters.ml.baselines import AlwaysBuyBaseline, RuleDipBaseline
from app.adapters.ml.boosting import LgbmModel, XgbModel
from app.adapters.ml.ensemble import EnsembleModel
from app.adapters.ml.tabular import HgbModel, LogregModel
from app.application.ml.evaluate import ModelResult, evaluate_walk_forward
from app.config.models import AppConfig
from app.domain.ml.dataset import Sample, build_dataset
from app.domain.ml.features import FeatureSpec
from app.domain.ml.metrics import MetricSet
from app.domain.ml.ports import Artifact
from app.domain.ml.train_spec import TrainSpec


class RunError(Exception):
    def __init__(self, code: str, message: str) -> None:
        self.code = code
        self.message = message
        super().__init__(message)


async def start_run(
    universe,
    repo,
    cfg: AppConfig,
    *,
    models: list[str],
    kind: str,
    seed: int | None,
    config_dir: str = "config",
) -> list[dict]:
    ml = cfg.ml
    chosen = models or [key for key in ml.enabled_models if key != "jev"]
    if "jev" in chosen:
        raise RunError("jev", "Jev is not fitted locally")
    unknown = [key for key in chosen if key not in _FACTORIES]
    if unknown:
        raise RunError("unknown", "unknown model " + ", ".join(unknown))
    dataset = build_dataset(
        await universe.all_bars(),
        spec=_feature_spec(ml),
        horizon=ml.horizon_days,
        threshold_pct=ml.label_threshold_pct,
        multiclass=ml.label_multiclass,
        vix=read_close_series(resolve_file(config_dir, cfg.data.india_vix_file)),
        flows=read_flow_series(resolve_file(config_dir, cfg.data.fii_dii_file)),
    )
    if not dataset.rows:
        raise RunError("empty", "not enough labelled history")
    used_seed = ml.bootstrap_seed if seed is None else seed
    spec = _train_spec(ml, used_seed)
    factories = {key: _FACTORIES[key](spec, cfg.dip_rules.min_drop_pct, ml.ensemble_weights) for key in chosen}
    artifact_dir = Path(ml.artifact_dir)
    if kind == "train":
        results = await _train(dataset.rows, factories, artifact_dir)
    elif kind == "walk_forward":
        results = await evaluate_walk_forward(
            dataset.rows,
            factories,
            test_days=ml.test_days,
            embargo_days=ml.embargo_days,
            min_train_days=ml.min_train_days,
            bins=ml.calibration_bins,
            bootstrap_samples=0,
            seed=used_seed,
            artifact_dir=artifact_dir,
            min_drop_pct=cfg.dip_rules.min_drop_pct,
        )
    else:
        raise RunError("unknown", "kind must be train or walk_forward")
    saved = []
    for key, result in results.items():
        row = _run_row(key, kind, used_seed, result, ml.mode_per_model.get(key, "shadow"))
        stored = repo.save_run(row)
        if kind == "walk_forward":
            repo.save_metrics(row)
        saved.append(stored)
    return saved


def _run_row(key: str, kind: str, seed: int, result: ModelResult, mode: str) -> dict:
    pooled = _metric_view(result.pooled)
    return {
        "model": key,
        "mode": mode,
        "scope": "walk_forward" if kind == "walk_forward" else "train",
        "kind": kind,
        "seed": seed,
        "status": "succeeded",
        "artifact_hash": result.artifact_hash,
        "artifact_path": result.artifact_path,
        "accuracy": pooled["accuracy"],
        "balanced_accuracy": pooled["balanced_accuracy"],
        "precision": pooled["precision"],
        "recall": pooled["recall"],
        "f1": pooled["f1"],
        "roc_auc": pooled["roc_auc"],
        "pr_auc": pooled["pr_auc"],
        "brier": pooled["brier"],
        "log_loss": pooled["log_loss"],
        "n": pooled["n"],
        "confusion": pooled["confusion"],
        "calibration": pooled["calibration"],
        "decision_value": pooled["decision_value"],
        "reason": pooled["reason"],
        "folds": [
            {
                "test_start": fold.test_start,
                "test_end": fold.test_end,
                "n_train": fold.n_train,
                "n_test": fold.n_test,
                "accuracy": fold.metrics.accuracy,
                "f1": fold.metrics.f1,
                "n": fold.metrics.n,
            }
            for fold in result.folds
        ],
    }


def _metric_view(metrics: MetricSet) -> dict:
    return {
        "n": metrics.n,
        "accuracy": metrics.accuracy,
        "balanced_accuracy": metrics.balanced_accuracy,
        "precision": metrics.precision,
        "recall": metrics.recall,
        "f1": metrics.f1,
        "roc_auc": metrics.roc_auc,
        "pr_auc": metrics.pr_auc,
        "brier": metrics.brier,
        "log_loss": metrics.log_loss,
        "confusion": metrics.confusion,
        "calibration": [
            {
                "lower": item.lower,
                "upper": item.upper,
                "count": item.count,
                "mean_predicted": item.mean_predicted,
                "fraction_positive": item.fraction_positive,
            }
            for item in metrics.calibration
        ],
        "decision_value": metrics.decision_value,
        "decision_value_ci": list(metrics.decision_value_ci) if metrics.decision_value_ci else None,
        "reason": metrics.reason,
    }


async def _train(rows: tuple[Sample, ...], factories: dict, artifact_dir: Path) -> dict[str, ModelResult]:
    from app.adapters.ml.artifacts import write_artifact

    results: dict[str, ModelResult] = {}
    single = len({sample.up for sample in rows}) < 2
    for key, factory in factories.items():
        if single:
            results[key] = ModelResult(_empty_metrics(), None, None, [])
            continue
        model = factory()
        artifact: Artifact = model.fit(rows)
        path = None
        digest = None
        if artifact.payload:
            stored, digest = write_artifact(artifact_dir, artifact.payload)
            path = str(stored)
        results[key] = ModelResult(_empty_metrics(), digest, path, [])
    return results


def _empty_metrics() -> MetricSet:
    return MetricSet(0, None, None, None, None, None, None, None, None, None, None, (), None, None, "train")


def _feature_spec(ml) -> FeatureSpec:
    windows = ml.features
    return FeatureSpec(
        version=windows.feature_set_version,
        return_days=tuple(windows.return_days),
        rsi_period=windows.rsi_period,
        macd_fast=windows.macd_fast,
        macd_slow=windows.macd_slow,
        macd_signal=windows.macd_signal,
        bollinger_period=windows.bollinger_period,
        bollinger_std=windows.bollinger_std,
        atr_period=windows.atr_period,
        sma_windows=tuple(windows.sma_windows),
        week52_days=windows.week52_days,
        vol_windows=tuple(windows.vol_windows),
        volume_z_window=windows.volume_z_window,
        relative_strength_days=windows.relative_strength_days,
        min_history_days=ml.min_history_days,
    )


def _train_spec(ml, seed: int) -> TrainSpec:
    return TrainSpec(
        seed=seed,
        threshold=ml.probability_threshold,
        max_depth=ml.max_depth,
        learning_rate=ml.learning_rate,
        n_estimators=ml.n_estimators,
        logreg_c=ml.logreg_c,
        depth_grid=tuple(ml.depth_grid),
        calibration_days=ml.calibration_days,
        embargo_days=ml.embargo_days,
    )


def _always(_spec, _min_drop, _weights):
    return lambda: AlwaysBuyBaseline()


def _dip(_spec, min_drop, _weights):
    return lambda: RuleDipBaseline(min_drop)


def _logreg(spec, _min_drop, _weights):
    return lambda: LogregModel(spec)


def _hgb(spec, _min_drop, _weights):
    return lambda: HgbModel(spec)


def _xgb(spec, _min_drop, _weights):
    return lambda: XgbModel(spec)


def _lgbm(spec, _min_drop, _weights):
    return lambda: LgbmModel(spec)


def _ensemble(spec, _min_drop, weights):
    return lambda: EnsembleModel(spec, weights)


_FACTORIES = {
    "baseline_always": _always,
    "baseline_dip": _dip,
    "logreg": _logreg,
    "hgb": _hgb,
    "xgb": _xgb,
    "lgbm": _lgbm,
    "ensemble": _ensemble,
}
