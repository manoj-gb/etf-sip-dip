"""Token bucket. `acquire(wait=False)` fails instead of sleeping."""

from __future__ import annotations

from datetime import datetime


class RateLimited(Exception):
    pass


class TokenBucket:
    def __init__(self, per_sec: float, burst: int, clock: object) -> None:
        self.per_sec = per_sec
        self.burst = burst
        self._clock = clock
        self._tokens = float(burst)
        self._updated: datetime = clock.now_utc()

    def _refill(self) -> None:
        now = self._clock.now_utc()
        elapsed = (now - self._updated).total_seconds()
        self._updated = now
        self._tokens = min(float(self.burst), self._tokens + elapsed * self.per_sec)

    def try_acquire(self) -> bool:
        self._refill()
        if self._tokens < 1:
            return False
        self._tokens -= 1
        return True

    async def acquire(self, wait: bool = True) -> None:
        if self.try_acquire():
            return
        if not wait:
            raise RateLimited()
        raise RateLimited()
