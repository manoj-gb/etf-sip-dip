"""Incremental XIRR ladder and a block-bootstrap interval on the last step."""

from __future__ import annotations

import random
from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True)
class Step:
    name: str
    xirr: Decimal | None
    increment: Decimal | None
    ci_low: Decimal | None
    ci_high: Decimal | None


def _annualised_mean(values: list[Decimal]) -> Decimal:
    if not values:
        return Decimal(0)
    return sum(values, Decimal(0)) / Decimal(len(values)) * Decimal(252)


def block_bootstrap(
    excess: list[Decimal],
    *,
    block: int,
    samples: int,
    seed: int,
) -> tuple[Decimal, Decimal]:
    if not excess:
        return Decimal(0), Decimal(0)
    blocks = [excess[index : index + block] for index in range(0, len(excess), block)]
    rng = random.Random(seed)
    means: list[Decimal] = []
    for _ in range(samples):
        drawn: list[Decimal] = []
        while len(drawn) < len(excess):
            drawn.extend(rng.choice(blocks))
        means.append(_annualised_mean(drawn[: len(excess)]))
    means.sort()
    last = len(means) - 1
    return means[int(Decimal("0.025") * last)], means[int(Decimal("0.975") * last)]


def ladder(
    named: list[tuple[str, Decimal | None]],
    excess: list[Decimal],
    *,
    block: int,
    samples: int,
    seed: int,
) -> tuple[Step, ...]:
    low, high = block_bootstrap(excess, block=block, samples=samples, seed=seed)
    steps: list[Step] = []
    previous: Decimal | None = None
    for index, (name, rate) in enumerate(named):
        increment = None if rate is None or previous is None else rate - previous
        last = index == len(named) - 1
        steps.append(Step(name, rate, increment, low if last else None, high if last else None))
        if rate is not None:
            previous = rate
    return tuple(steps)
