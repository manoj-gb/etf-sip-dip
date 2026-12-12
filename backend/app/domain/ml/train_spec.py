"""Training knobs passed into a model. The values come from config."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class TrainSpec:
    seed: int
    threshold: float
    max_depth: int
    learning_rate: float
    n_estimators: int
    logreg_c: float
    depth_grid: tuple[int, ...]
    calibration_days: int
    embargo_days: int
