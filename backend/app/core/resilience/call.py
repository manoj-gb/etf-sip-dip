"""Decorator order: rate limit, then breaker, then retry, then timeout."""

from __future__ import annotations

import asyncio
import random
from collections.abc import Awaitable, Callable

from app.core.resilience.breaker import CircuitBreaker, CircuitOpen
from app.core.resilience.ratelimit import TokenBucket
from app.core.resilience.retry import retry_call


async def protected_call(
    operation: Callable[[], Awaitable[object]],
    *,
    limiter: TokenBucket,
    breaker: CircuitBreaker,
    timeout_sec: float,
    safe_retry: bool,
    max_attempts: int,
    backoff_base_ms: int,
    backoff_max_ms: int,
    rng: random.Random | None = None,
    sleep: Callable[[float], Awaitable[None]] | None = None,
) -> object:
    await limiter.acquire(wait=False)
    if not breaker.allow():
        raise CircuitOpen(breaker.name)

    async def once() -> object:
        return await asyncio.wait_for(operation(), timeout=timeout_sec)

    try:
        if safe_retry:
            result = await retry_call(
                once,
                max_attempts=max_attempts,
                base_ms=backoff_base_ms,
                max_ms=backoff_max_ms,
                rng=rng or random.Random(),
                sleep=sleep or asyncio.sleep,
            )
        else:
            result = await once()
    except Exception:
        breaker.record_failure()
        raise
    breaker.record_success()
    return result
