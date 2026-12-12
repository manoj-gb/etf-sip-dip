"""Population stability between an older feature window and a recent one."""

from __future__ import annotations

import math

_FLOOR = 1e-4


def population_stability(reference: list[float], current: list[float], bins: int) -> float | None:
    if len(reference) < 2 or not current or bins < 2:
        return None
    edges = _edges(reference, bins)
    if len(edges) < 2:
        return None
    width = len(edges) - 1
    ref_counts = [0] * width
    cur_counts = [0] * width
    for value in reference:
        ref_counts[_slot(value, edges)] += 1
    for value in current:
        cur_counts[_slot(value, edges)] += 1
    ref_share = _share(ref_counts)
    cur_share = _share(cur_counts)
    score = 0.0
    for expected, actual in zip(ref_share, cur_share, strict=True):
        score += (actual - expected) * math.log(actual / expected)
    return score


def drift_report(
    reference: dict[str, list[float]],
    current: dict[str, list[float]],
    *,
    bins: int,
    alert: float,
) -> list[dict]:
    flags = []
    for name in sorted(set(reference) & set(current)):
        score = population_stability(reference[name], current[name], bins)
        if score is None or score <= alert:
            continue
        flags.append({"feature": name, "psi": score})
    return flags


def _edges(values: list[float], bins: int) -> list[float]:
    ordered = sorted(values)
    edges = []
    last = len(ordered) - 1
    for step in range(bins + 1):
        position = last * step / bins
        lower = int(position)
        upper = min(lower + 1, last)
        weight = position - lower
        edges.append(ordered[lower] * (1 - weight) + ordered[upper] * weight)
    unique = [edges[0]]
    for edge in edges[1:]:
        if edge > unique[-1]:
            unique.append(edge)
    return unique


def _slot(value: float, edges: list[float]) -> int:
    slot = 0
    for index in range(1, len(edges) - 1):
        if value >= edges[index]:
            slot = index
        else:
            break
    return slot


def _share(counts: list[int]) -> list[float]:
    total = sum(counts) or 1
    lifted = [max(count / total, _FLOOR) for count in counts]
    scale = sum(lifted)
    return [item / scale for item in lifted]
