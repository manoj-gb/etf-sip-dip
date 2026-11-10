"""Inbound request windows for login-adjacent and mutating routes."""

from __future__ import annotations

from datetime import datetime


class WindowLimiter:
    def __init__(self, clock: object) -> None:
        self._clock = clock
        self._hits: dict[str, list[datetime]] = {}

    def allow(self, key: str, limit: int, seconds: int) -> bool:
        now = self._clock.now_utc()
        recent = [item for item in self._hits.get(key, []) if (now - item).total_seconds() < seconds]
        if len(recent) >= limit:
            self._hits[key] = recent
            return False
        recent.append(now)
        self._hits[key] = recent
        return True
