"""Expanding walk-forward folds. The embargo is a gap of trading days, not calendar days."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class Fold:
    train_dates: tuple[date, ...]
    test_dates: tuple[date, ...]


def walk_forward_folds(
    dates: list[date],
    *,
    test_days: int,
    embargo_days: int,
    min_train_days: int,
) -> list[Fold]:
    if test_days < 1 or embargo_days < 0 or min_train_days < 1:
        raise ValueError("walk-forward windows must be positive")
    ordered = tuple(sorted(set(dates)))
    folds: list[Fold] = []
    start = min_train_days + embargo_days
    while start + test_days <= len(ordered):
        train = ordered[: start - embargo_days]
        test = ordered[start : start + test_days]
        folds.append(Fold(train, test))
        start += test_days
    return folds
