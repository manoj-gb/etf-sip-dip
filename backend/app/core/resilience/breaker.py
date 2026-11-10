"""Circuit breaker. Open means skip and alert, never guess."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta


class CircuitOpen(Exception):
    def __init__(self, provider: str) -> None:
        self.provider = provider
        super().__init__(provider)


@dataclass
class BreakerPolicy:
    failure_threshold: int
    window_sec: int
    cooldown_sec: int
    probe_calls: int


@dataclass
class BreakerSnapshot:
    state: str = "closed"
    consecutive_failures: int = 0
    opened_at: datetime | None = None
    next_probe_at: datetime | None = None
    probes_used: int = 0
    window_started: datetime | None = None


class CircuitBreaker:
    def __init__(self, name: str, policy: BreakerPolicy, clock: object) -> None:
        self.name = name
        self.policy = policy
        self._clock = clock
        self.snapshot = BreakerSnapshot()

    def allow(self) -> bool:
        now = self._clock.now_utc()
        snap = self.snapshot
        if snap.state == "open":
            if snap.next_probe_at is not None and now >= snap.next_probe_at:
                snap.state = "half_open"
                snap.probes_used = 0
            else:
                return False
        if snap.state == "half_open":
            if snap.probes_used >= self.policy.probe_calls:
                return False
            snap.probes_used += 1
            return True
        return True

    def record_success(self) -> None:
        self.snapshot = BreakerSnapshot(state="closed")

    def record_failure(self) -> None:
        now = self._clock.now_utc()
        snap = self.snapshot
        if snap.window_started is None or (now - snap.window_started).total_seconds() > self.policy.window_sec:
            snap.window_started = now
            snap.consecutive_failures = 0
        snap.consecutive_failures += 1
        if snap.state == "half_open" or snap.consecutive_failures >= self.policy.failure_threshold:
            snap.state = "open"
            snap.opened_at = now
            snap.next_probe_at = now + timedelta(seconds=self.policy.cooldown_sec)
            snap.probes_used = 0
