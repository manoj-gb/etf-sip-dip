"""Rate limit, breaker, and timeout around a broker. Placement is not retried blindly."""

from __future__ import annotations

import random

from app.core.resilience.breaker import BreakerPolicy, CircuitBreaker
from app.core.resilience.call import protected_call
from app.core.resilience.ratelimit import TokenBucket
from app.domain.ports import BrokerOrder, OrderRequest
from app.domain.records import ProviderState


class ResilientBroker:
    def __init__(
        self,
        inner: object,
        clock: object,
        *,
        name: str = "paper",
        timeout_sec: float = 8,
        max_attempts: int = 3,
        backoff_base_ms: int = 500,
        backoff_max_ms: int = 8000,
        provider_repo: object | None = None,
    ) -> None:
        self._inner = inner
        self.name = name
        self.timeout_sec = timeout_sec
        self.max_attempts = max_attempts
        self.backoff_base_ms = backoff_base_ms
        self.backoff_max_ms = backoff_max_ms
        self.provider_repo = provider_repo
        self._limiter = TokenBucket(per_sec=20, burst=20, clock=clock)
        self._breaker = CircuitBreaker(
            name,
            BreakerPolicy(failure_threshold=5, window_sec=120, cooldown_sec=60, probe_calls=1),
            clock,
        )
        self._rng = random.Random(0)

    async def _call(self, operation, *, safe_retry: bool) -> object:
        try:
            result = await protected_call(
                operation,
                limiter=self._limiter,
                breaker=self._breaker,
                timeout_sec=self.timeout_sec,
                safe_retry=safe_retry,
                max_attempts=self.max_attempts if safe_retry else 1,
                backoff_base_ms=self.backoff_base_ms,
                backoff_max_ms=self.backoff_max_ms,
                rng=self._rng,
            )
        except Exception:
            await self._persist()
            raise
        await self._persist()
        return result

    async def _persist(self) -> None:
        if self.provider_repo is None:
            return
        snap = self._breaker.snapshot
        await self.provider_repo.save(
            ProviderState(
                provider=self.name,
                kind="broker",
                breaker_state=snap.state,
                consecutive_failures=snap.consecutive_failures,
                opened_at=snap.opened_at,
                next_probe_at=snap.next_probe_at,
            )
        )

    async def get_order(self, client_order_id: str) -> BrokerOrder | None:
        found = await self._call(lambda: self._inner.get_order(client_order_id), safe_retry=True)
        return found if isinstance(found, BrokerOrder) or found is None else None

    async def place_order(self, order: OrderRequest) -> BrokerOrder:
        existing = await self.get_order(order.client_order_id)
        if existing is not None:
            return existing
        placed = await self._call(lambda: self._inner.place_order(order), safe_retry=False)
        assert isinstance(placed, BrokerOrder)
        return placed

    async def cancel_order(self, client_order_id: str) -> BrokerOrder:
        cancelled = await self._call(lambda: self._inner.cancel_order(client_order_id), safe_retry=True)
        assert isinstance(cancelled, BrokerOrder)
        return cancelled

    async def modify_order(self, client_order_id: str, limit_price_paise: int) -> BrokerOrder:
        modified = await self._call(
            lambda: self._inner.modify_order(client_order_id, limit_price_paise),
            safe_retry=False,
        )
        assert isinstance(modified, BrokerOrder)
        return modified
