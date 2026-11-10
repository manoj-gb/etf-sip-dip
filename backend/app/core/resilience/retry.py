"""Bounded exponential backoff with jitter. Safe calls only."""

from __future__ import annotations

import random
from collections.abc import Awaitable, Callable


def backoff_delay_ms(attempt: int, base_ms: int, max_ms: int, rng: random.Random) -> int:
    cap = min(max_ms, base_ms * (2**attempt))
    if cap <= 0:
        return 0
    return rng.randint(0, cap)


async def retry_call(
    operation: Callable[[], Awaitable[object]],
    *,
    max_attempts: int,
    base_ms: int,
    max_ms: int,
    rng: random.Random,
    sleep: Callable[[float], Awaitable[None]],
) -> object:
    last_error: Exception | None = None
    for attempt in range(max_attempts):
        try:
            return await operation()
        except Exception as exc:
            last_error = exc
            if attempt + 1 >= max_attempts:
                break
            delay_ms = backoff_delay_ms(attempt, base_ms, max_ms, rng)
            await sleep(delay_ms / 1000)
    assert last_error is not None
    raise last_error
