"""In-process TTL cache. Decision-time quotes are not stored here."""

from __future__ import annotations

from datetime import datetime

from app.core.clock import SystemClock


class TTLCache:
    def __init__(self, ttl_sec: int, clock: object | None = None) -> None:
        self.ttl_sec = ttl_sec
        self._clock = clock or SystemClock()
        self._items: dict[str, tuple[datetime, object]] = {}

    def get(self, key: str) -> object | None:
        found = self._items.get(key)
        if found is None:
            return None
        stored_at, value = found
        age = (self._clock.now_utc() - stored_at).total_seconds()
        if age > self.ttl_sec:
            self._items.pop(key, None)
            return None
        return value

    def set(self, key: str, value: object) -> None:
        self._items[key] = (self._clock.now_utc(), value)

    def invalidate(self, key: str | None = None) -> None:
        if key is None:
            self._items.clear()
        else:
            self._items.pop(key, None)
