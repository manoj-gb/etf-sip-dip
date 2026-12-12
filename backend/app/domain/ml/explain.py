"""Local explanation by replacing one feature at a time with a reference value."""

from __future__ import annotations

from collections.abc import Callable


def permute(
    features: dict[str, float],
    score: Callable[[dict[str, float]], float],
    reference: dict[str, float],
    top_n: int,
) -> list[dict]:
    base = float(score(features))
    ranked: list[tuple[str, float, float]] = []
    for name in sorted(features):
        if name not in reference:
            continue
        changed = dict(features)
        changed[name] = reference[name]
        ranked.append((name, float(features[name]), base - float(score(changed))))
    ranked.sort(key=lambda item: abs(item[2]), reverse=True)
    return [
        {"feature": name, "value": value, "contribution": contribution} for name, value, contribution in ranked[:top_n]
    ]
