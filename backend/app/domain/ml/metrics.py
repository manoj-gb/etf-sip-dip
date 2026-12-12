"""Classification and decision-value metrics.

Ranking metrics are empty when every kept row has the same outcome. Abstentions
are left out of the scores. The bootstrap interval uses the generator the caller
passes in.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    brier_score_loss,
    confusion_matrix,
    f1_score,
    log_loss,
    precision_score,
    recall_score,
    roc_auc_score,
)


@dataclass(frozen=True)
class ReliabilityBin:
    lower: float
    upper: float
    count: int
    mean_predicted: float
    fraction_positive: float


@dataclass(frozen=True)
class MetricSet:
    n: int
    accuracy: float | None
    balanced_accuracy: float | None
    precision: float | None
    recall: float | None
    f1: float | None
    roc_auc: float | None
    pr_auc: float | None
    brier: float | None
    log_loss: float | None
    confusion: list[list[int]] | None
    calibration: tuple[ReliabilityBin, ...]
    decision_value: float | None
    decision_value_ci: tuple[float, float] | None
    reason: str | None


def compute_metrics(
    y_true: list[bool],
    p_up: list[float],
    *,
    predicted: list[str],
    forward_returns: list[float],
    baseline_returns: list[float],
    bins: int,
    bootstrap_samples: int,
    rng: np.random.Generator,
) -> MetricSet:
    if not len(y_true) == len(p_up) == len(predicted) == len(forward_returns):
        raise ValueError("metric inputs must be the same length")
    kept = [i for i, label in enumerate(predicted) if label in {"up", "down"}]
    value, interval = _decision_value(predicted, forward_returns, baseline_returns, bootstrap_samples, rng)
    if not kept:
        return MetricSet(0, None, None, None, None, None, None, None, None, None, None, (), None, None, "all_abstain")
    y = np.asarray([1 if y_true[i] else 0 for i in kept])
    prob = np.asarray([p_up[i] for i in kept], dtype=float)
    hard = np.asarray([1 if predicted[i] == "up" else 0 for i in kept])
    single = len(set(y.tolist())) < 2
    roc = None if single else float(roc_auc_score(y, prob))
    pr = None if single else float(average_precision_score(y, prob))
    matrix = confusion_matrix(y, hard, labels=[0, 1]).tolist()
    return MetricSet(
        n=len(kept),
        accuracy=float(accuracy_score(y, hard)),
        balanced_accuracy=_balanced(matrix),
        precision=float(precision_score(y, hard, pos_label=1, zero_division=0)),
        recall=float(recall_score(y, hard, pos_label=1, zero_division=0)),
        f1=float(f1_score(y, hard, pos_label=1, zero_division=0)),
        roc_auc=roc,
        pr_auc=pr,
        brier=float(brier_score_loss(y, prob)),
        log_loss=float(log_loss(y, prob, labels=[0, 1])),
        confusion=matrix,
        calibration=tuple(_bins(prob, y, bins)),
        decision_value=value,
        decision_value_ci=interval,
        reason="single_class" if single else None,
    )


def _balanced(matrix: list[list[int]]) -> float | None:
    true_negative, false_positive = matrix[0]
    false_negative, true_positive = matrix[1]
    negatives = true_negative + false_positive
    positives = true_positive + false_negative
    if negatives == 0 or positives == 0:
        return None
    return (true_negative / negatives + true_positive / positives) / 2


def _decision_value(
    predicted: list[str],
    forward_returns: list[float],
    baseline_returns: list[float],
    samples: int,
    rng: np.random.Generator,
) -> tuple[float | None, tuple[float, float] | None]:
    buys = [forward_returns[i] for i, label in enumerate(predicted) if label == "up"]
    if not buys or not baseline_returns:
        return None, None
    buy = np.asarray(buys, dtype=float)
    base = np.asarray(baseline_returns, dtype=float)
    value = float(buy.mean() - base.mean())
    if samples <= 0:
        return value, None
    diffs = np.empty(samples)
    for i in range(samples):
        diffs[i] = (
            rng.choice(buy, size=buy.size, replace=True).mean() - rng.choice(base, size=base.size, replace=True).mean()
        )
    low, high = np.percentile(diffs, [2.5, 97.5])
    return value, (float(low), float(high))


def _bins(prob: np.ndarray, y: np.ndarray, bins: int) -> list[ReliabilityBin]:
    width = 1.0 / bins
    groups: list[list[tuple[float, float]]] = [[] for _ in range(bins)]
    for chance, actual in zip(prob, y, strict=True):
        slot = bins - 1 if chance >= 1 else min(bins - 1, int(chance / width))
        groups[slot].append((float(chance), float(actual)))
    found: list[ReliabilityBin] = []
    for slot, group in enumerate(groups):
        if not group:
            continue
        count = len(group)
        upper = 1.0 if slot == bins - 1 else (slot + 1) * width
        found.append(
            ReliabilityBin(
                lower=slot * width,
                upper=upper,
                count=count,
                mean_predicted=sum(item[0] for item in group) / count,
                fraction_positive=sum(item[1] for item in group) / count,
            )
        )
    return found
