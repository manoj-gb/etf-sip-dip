"""Metric snapshots. Ranking metrics stay empty when they are undefined."""

import numpy as np
import pytest

from app.domain.ml.metrics import compute_metrics

_Y = [True, False, True, False, True]
_P = [0.8, 0.7, 0.4, 0.3, 0.6]
_PREDICTED = ["up", "up", "down", "down", "up"]
_FORWARD = [0.02, -0.01, 0.05, 0.0, 0.03]
_BASELINE = [0.01, 0.01]


def _metrics(rng: np.random.Generator, **overrides):
    args = {
        "y_true": _Y,
        "p_up": _P,
        "predicted": _PREDICTED,
        "forward_returns": _FORWARD,
        "baseline_returns": _BASELINE,
        "bins": 2,
        "bootstrap_samples": 200,
        "rng": rng,
    }
    args.update(overrides)
    return compute_metrics(**args)


def test_classification_metrics_match_the_hand_built_sample() -> None:
    result = _metrics(np.random.default_rng(42))
    assert result.n == 5
    assert result.reason is None
    assert result.accuracy == pytest.approx(0.6)
    assert result.balanced_accuracy == pytest.approx(0.5833333333333333)
    assert result.precision == pytest.approx(2 / 3)
    assert result.recall == pytest.approx(2 / 3)
    assert result.f1 == pytest.approx(2 / 3)
    assert result.roc_auc == pytest.approx(2 / 3)
    assert result.pr_auc == pytest.approx(0.8055555555555556)
    assert result.brier == pytest.approx(0.228)
    assert result.log_loss == pytest.approx(0.6421815310438047)
    assert result.confusion == [[1, 1], [1, 2]]
    assert [(item.count, item.mean_predicted, item.fraction_positive) for item in result.calibration] == [
        (2, pytest.approx(0.35), pytest.approx(0.5)),
        (3, pytest.approx(0.7), pytest.approx(2 / 3)),
    ]


def test_decision_value_is_buy_return_minus_baseline() -> None:
    result = _metrics(np.random.default_rng(42), bootstrap_samples=0)
    assert result.decision_value == pytest.approx((0.02 - 0.01 + 0.03) / 3 - 0.01)
    assert result.decision_value_ci is None


def test_bootstrap_interval_repeats_for_the_same_generator_seed() -> None:
    first = _metrics(np.random.default_rng(42))
    second = _metrics(np.random.default_rng(42))
    other = _metrics(np.random.default_rng(7))
    assert first.decision_value_ci == second.decision_value_ci
    assert first.decision_value_ci is not None
    assert first.decision_value_ci[0] <= first.decision_value_ci[1]
    assert other.decision_value_ci != first.decision_value_ci


def test_single_class_leaves_ranking_metrics_empty() -> None:
    result = _metrics(
        np.random.default_rng(1),
        y_true=[True, True, True],
        p_up=[0.8, 0.4, 0.6],
        predicted=["up", "down", "up"],
        forward_returns=[0.01, 0.02, 0.03],
        baseline_returns=[0.01],
    )
    assert result.reason == "single_class"
    assert result.roc_auc is None
    assert result.pr_auc is None
    assert result.accuracy == pytest.approx(2 / 3)


def test_a_flat_call_is_not_scored_as_a_down() -> None:
    result = _metrics(
        np.random.default_rng(1),
        y_true=[False, False],
        p_up=[0.2, 0.2],
        predicted=["flat", "down"],
        forward_returns=[-0.02, -0.02],
        baseline_returns=[0.0],
        bootstrap_samples=0,
    )
    assert result.n == 1
    assert result.accuracy == pytest.approx(1.0)
    assert result.confusion == [[1, 0], [0, 0]]


def test_only_flat_calls_leave_the_scores_empty() -> None:
    result = _metrics(
        np.random.default_rng(1),
        y_true=[False],
        p_up=[0.4],
        predicted=["flat"],
        forward_returns=[-0.02],
        baseline_returns=[0.0],
        bootstrap_samples=0,
    )
    assert result.n == 0
    assert result.reason == "all_abstain"
    assert result.accuracy is None


def test_all_abstains_leave_every_score_empty() -> None:
    result = _metrics(
        np.random.default_rng(1),
        y_true=[True, False],
        p_up=[0.6, 0.4],
        predicted=["abstain", "abstain"],
        forward_returns=[0.01, -0.02],
        baseline_returns=[0.01],
    )
    assert result.n == 0
    assert result.reason == "all_abstain"
    assert result.accuracy is None
    assert result.roc_auc is None
    assert result.brier is None
    assert result.confusion is None
    assert result.decision_value is None
    assert result.calibration == ()
