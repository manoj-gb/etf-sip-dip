"""Train/test split and the out-of-sample degradation warning."""

from __future__ import annotations

import itertools
from datetime import date
from decimal import Decimal


def grid_cells(grid: dict[str, list]) -> list[dict]:
    if not grid:
        return [{}]
    keys = list(grid)
    return [dict(zip(keys, values, strict=True)) for values in itertools.product(*(grid[key] for key in keys))]


def split_dates(dates: list[date], train_fraction: Decimal) -> tuple[list[date], list[date]]:
    if len(dates) < 2:
        return list(dates), []
    cut = int(Decimal(len(dates)) * train_fraction)
    cut = min(max(cut, 1), len(dates) - 1)
    return dates[:cut], dates[cut:]


def degradation_pp(in_sample: Decimal | None, out_of_sample: Decimal | None) -> Decimal | None:
    if in_sample is None or out_of_sample is None:
        return None
    return (in_sample - out_of_sample) * Decimal(100)


def degraded(gap: Decimal | None, threshold_pp: Decimal) -> bool:
    return gap is not None and gap > threshold_pp
