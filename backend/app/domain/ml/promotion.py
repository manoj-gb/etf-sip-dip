"""Whether a model may leave shadow, and whether a gating model must return."""

from __future__ import annotations

from dataclasses import dataclass

_LOWER_IS_BETTER = frozenset({"brier", "log_loss"})
_BASELINES = ("baseline_always", "baseline_dip")


@dataclass(frozen=True)
class Series:
    samples: int
    days: int
    value: float | None
    calibration_gap: float | None


def assess(
    *,
    model_key: str,
    model: Series,
    baselines: dict[str, Series],
    metric: str,
    min_days: int,
    min_samples: int,
    max_calibration_gap: float,
) -> dict:
    reasons: list[str] = []
    if model_key in _BASELINES:
        reasons.append("baselines stay in shadow")
    if model.days < min_days:
        reasons.append(f"observed {model.days} days, need {min_days}")
    if model.samples < min_samples:
        reasons.append(f"observed {model.samples} samples, need {min_samples}")
    if model.value is None:
        reasons.append(f"no {metric} for this model")
    reported: dict[str, float | None] = {}
    for name in _BASELINES:
        series = baselines.get(name)
        value = None if series is None else series.value
        reported[name] = value
        if value is None:
            reasons.append(f"no {metric} for {name}")
        elif model.value is not None and not _beats(model.value, value, metric):
            reasons.append(f"{metric} {model.value:.3f} does not beat {name} {value:.3f}")
    if model.calibration_gap is None:
        reasons.append("no calibration bins")
        calibration_ok = False
    elif model.calibration_gap > max_calibration_gap:
        reasons.append(f"calibration gap {model.calibration_gap:.3f} exceeds {max_calibration_gap:.3f}")
        calibration_ok = False
    else:
        calibration_ok = True
    return {
        "eligible": not reasons,
        "days_observed": model.days,
        "samples": model.samples,
        "metric": metric,
        "model_value": model.value,
        "baselines": reported,
        "calibration_ok": calibration_ok,
        "reasons": reasons,
    }


def should_demote(mode: str, evidence: dict, *, min_days: int, min_samples: int) -> bool:
    if mode != "gating":
        return False
    if evidence["days_observed"] < min_days or evidence["samples"] < min_samples:
        return False
    return not evidence["eligible"]


def _beats(model_value: float, baseline_value: float, metric: str) -> bool:
    if metric in _LOWER_IS_BETTER:
        return model_value < baseline_value
    return model_value > baseline_value
