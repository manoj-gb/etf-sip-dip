"""Ordered provider fallback. A stale quote is not a price."""

from __future__ import annotations

import random
from collections.abc import Awaitable, Callable

from app.core.resilience.breaker import BreakerPolicy, CircuitBreaker
from app.core.resilience.call import protected_call
from app.core.resilience.ratelimit import TokenBucket
from app.domain.ports import Quote
from app.domain.records import ProviderState


class NoFreshQuote(Exception):
    def __init__(self, symbol: str) -> None:
        self.symbol = symbol
        super().__init__(symbol)


class ChainedMarketData:
    def __init__(
        self,
        providers: list,
        *,
        freshness_sec: int,
        clock: object,
        on_failover: Callable[[str, str], None],
        timeout_sec: float = 8,
        max_attempts: int = 1,
        backoff_base_ms: int = 1,
        backoff_max_ms: int = 1,
        limiters: dict[str, TokenBucket] | None = None,
        breakers: dict[str, CircuitBreaker] | None = None,
        sleep: Callable[[float], Awaitable[None]] | None = None,
        provider_repo: object | None = None,
    ) -> None:
        self.providers = providers
        self.freshness_sec = freshness_sec
        self.clock = clock
        self.on_failover = on_failover
        self.timeout_sec = timeout_sec
        self.max_attempts = max_attempts
        self.backoff_base_ms = backoff_base_ms
        self.backoff_max_ms = backoff_max_ms
        self.limiters = limiters or {}
        self.breakers = breakers or {}
        self.sleep = sleep
        self.provider_repo = provider_repo
        self._rng = random.Random(0)

    def _limiter(self, name: str) -> TokenBucket:
        if name not in self.limiters:
            self.limiters[name] = TokenBucket(per_sec=100, burst=100, clock=self.clock)
        return self.limiters[name]

    async def _breaker(self, name: str) -> CircuitBreaker:
        if name not in self.breakers:
            breaker = CircuitBreaker(
                name,
                BreakerPolicy(failure_threshold=5, window_sec=120, cooldown_sec=60, probe_calls=1),
                self.clock,
            )
            if self.provider_repo is not None:
                row = await self.provider_repo.get(name)
                if row is not None:
                    breaker.snapshot.state = row.breaker_state
                    breaker.snapshot.consecutive_failures = row.consecutive_failures
                    breaker.snapshot.opened_at = row.opened_at
                    breaker.snapshot.next_probe_at = row.next_probe_at
            self.breakers[name] = breaker
        return self.breakers[name]

    async def _persist(self, name: str) -> None:
        if self.provider_repo is None:
            return
        snap = self.breakers[name].snapshot
        await self.provider_repo.save(
            ProviderState(
                provider=name,
                kind="data",
                breaker_state=snap.state,
                consecutive_failures=snap.consecutive_failures,
                opened_at=snap.opened_at,
                next_probe_at=snap.next_probe_at,
                last_error=None if snap.state == "closed" else snap.state,
            )
        )

    async def quote(self, symbol: str) -> Quote:
        for provider in self.providers:
            name = provider.name

            async def _call(provider=provider) -> Quote:
                return await provider.quote(symbol)

            breaker = await self._breaker(name)
            try:
                quote = await protected_call(
                    _call,
                    limiter=self._limiter(name),
                    breaker=breaker,
                    timeout_sec=self.timeout_sec,
                    safe_retry=self.max_attempts > 1,
                    max_attempts=self.max_attempts,
                    backoff_base_ms=self.backoff_base_ms,
                    backoff_max_ms=self.backoff_max_ms,
                    rng=self._rng,
                    sleep=self.sleep,
                )
            except Exception as exc:
                await self._persist(name)
                self.on_failover(name, type(exc).__name__)
                continue
            await self._persist(name)
            assert isinstance(quote, Quote)
            age = (self.clock.now_utc() - quote.as_of).total_seconds()
            if age > self.freshness_sec:
                self.on_failover(name, "stale")
                continue
            return quote
        raise NoFreshQuote(symbol)
