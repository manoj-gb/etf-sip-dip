import asyncio
import random
from datetime import UTC, datetime, timedelta

import pyotp
import pytest
from argon2 import PasswordHasher

from app.adapters.memory.repos import MemoryLoginRepo, MemoryProviderRepo
from app.application.auth import AuthFailed, AuthService, LoginGuard
from app.application.leader import MemoryLeaderLock, run_if_leader
from app.application.orders import BatchPlacer
from app.application.replay import ReplayHarness, ReplayMismatch
from app.core.cache import TTLCache
from app.core.clock import FakeClock
from app.core.inbound import WindowLimiter
from app.core.resilience.breaker import BreakerPolicy, CircuitBreaker, CircuitOpen
from app.core.resilience.call import protected_call
from app.core.resilience.ratelimit import RateLimited, TokenBucket
from app.core.resilience.retry import backoff_delay_ms
from app.core.secrets import SecretStore
from app.core.settings import Settings
from app.domain.ports import BrokerOrder, OrderRequest
from app.domain.records import ProviderState


def test_backoff_stays_inside_the_cap() -> None:
    rng = random.Random(1)
    for attempt in range(6):
        delay = backoff_delay_ms(attempt, base_ms=500, max_ms=8000, rng=rng)
        cap = min(8000, 500 * (2**attempt))
        assert 0 <= delay <= cap


def test_token_bucket_rejects_when_empty() -> None:
    clock = FakeClock(datetime(2026, 11, 10, tzinfo=UTC))
    bucket = TokenBucket(per_sec=1, burst=2, clock=clock)
    assert bucket.try_acquire()
    assert bucket.try_acquire()
    assert bucket.try_acquire() is False
    clock.advance(1)
    assert bucket.try_acquire()


def test_breaker_opens_and_probes() -> None:
    clock = FakeClock(datetime(2026, 11, 10, tzinfo=UTC))
    breaker = CircuitBreaker(
        "angel",
        BreakerPolicy(failure_threshold=2, window_sec=120, cooldown_sec=60, probe_calls=1),
        clock,
    )
    assert breaker.allow()
    breaker.record_failure()
    breaker.record_failure()
    assert breaker.snapshot.state == "open"
    assert breaker.allow() is False
    clock.advance(61)
    assert breaker.allow() is True
    breaker.record_success()
    assert breaker.snapshot.state == "closed"


async def test_protected_call_order_and_open_breaker() -> None:
    clock = FakeClock(datetime(2026, 11, 10, tzinfo=UTC))
    limiter = TokenBucket(per_sec=10, burst=2, clock=clock)
    breaker = CircuitBreaker(
        "paper",
        BreakerPolicy(failure_threshold=1, window_sec=30, cooldown_sec=30, probe_calls=1),
        clock,
    )
    calls = {"n": 0}

    async def boom() -> None:
        calls["n"] += 1
        raise TimeoutError("slow")

    with pytest.raises(TimeoutError):
        await protected_call(
            boom,
            limiter=limiter,
            breaker=breaker,
            timeout_sec=1,
            safe_retry=False,
            max_attempts=1,
            backoff_base_ms=1,
            backoff_max_ms=1,
        )
    assert breaker.snapshot.state == "open"
    with pytest.raises(CircuitOpen):
        await protected_call(
            boom,
            limiter=limiter,
            breaker=breaker,
            timeout_sec=1,
            safe_retry=False,
            max_attempts=1,
            backoff_base_ms=1,
            backoff_max_ms=1,
        )
    assert calls["n"] == 1


def test_inbound_window() -> None:
    clock = FakeClock(datetime(2026, 11, 10, tzinfo=UTC))
    limiter = WindowLimiter(clock)
    assert limiter.allow("ip", 1, 60)
    assert limiter.allow("ip", 1, 60) is False


def test_login_lockout_and_rate_limit() -> None:
    clock = FakeClock(datetime(2026, 11, 10, tzinfo=UTC))
    guard = LoginGuard(clock, per_min=10, failures=3, lockout_minutes=15)
    guard.record("1.1.1.1", False)
    guard.record("1.1.1.1", False)
    guard.record("1.1.1.1", False)
    with pytest.raises(AuthFailed) as locked:
        guard.check("1.1.1.1")
    assert locked.value.code == "locked"

    rate = LoginGuard(clock, per_min=2, failures=10, lockout_minutes=15)
    rate.record("2.2.2.2", False)
    rate.record("2.2.2.2", False)
    with pytest.raises(AuthFailed) as limited:
        rate.check("2.2.2.2")
    assert limited.value.code == "rate_limited"


async def test_auth_service_totp_and_idle(tmp_path) -> None:
    clock = FakeClock(datetime(2026, 11, 10, 4, 0, tzinfo=UTC))
    settings = Settings(
        _env_file=None,
        storage="memory",
        admin_password="test-password",
        viewer_password="viewer-password",
        app_secret_key="test-secret-key",
        totp_secret="JBSWY3DPEHPK3PXP",
        config_dir=str(tmp_path),
    )
    from app.adapters.memory.repos import MemoryConfigRepo
    from app.config.service import ConfigService

    config = ConfigService(str(tmp_path), MemoryConfigRepo(), clock, TTLCache(10, clock))
    hasher = PasswordHasher(time_cost=1, memory_cost=8, parallelism=1)
    auth = AuthService(settings, config, clock, MemoryLoginRepo(), hasher=hasher)
    role, token = await auth.login("test-password", None, "127.0.0.1")
    assert role == "owner"
    principal = await auth.principal(token)
    assert principal["role"] == "owner"
    clock.advance(31 * 60)
    with pytest.raises(AuthFailed):
        await auth.principal(token)

    cfg = await config.effective()
    cfg.auth.totp_enabled = True
    cfg.auth.viewer_enabled = True

    class _Fixed(_Config):
        async def effective(self):
            return cfg

    auth._config = _Fixed()
    code = pyotp.TOTP(settings.totp_secret).at(int(clock.now_utc().timestamp()))
    viewer_role, _viewer_token = await auth.login("viewer-password", code, "10.0.0.8")
    assert viewer_role == "viewer"
    with pytest.raises(AuthFailed):
        await auth.login("viewer-password", "000000", "10.0.0.9")


class _Config:
    pass


def test_replay_reproduces_and_flags_mismatch() -> None:
    harness = ReplayHarness()
    harness.register(lambda snapshot: snapshot["value"] * 2)
    assert harness.replay({"value": 3}, 6) == 6
    with pytest.raises(ReplayMismatch):
        harness.replay({"value": 3}, 5)


async def test_shutdown_records_partial_batch() -> None:
    recorded: list[dict] = []
    started = asyncio.Event()

    async def place(order: OrderRequest) -> BrokerOrder:
        if order.symbol == "BBB":
            started.set()
            await asyncio.Event().wait()
        return BrokerOrder(
            order.client_order_id,
            order.symbol,
            order.side,
            order.qty,
            order.limit_price_paise,
            "filled",
            order.qty,
        )

    async def record(event: dict) -> None:
        recorded.append(event)

    placer = BatchPlacer(place, record)
    orders = [
        OrderRequest("a", "AAA", "buy", 1, 100),
        OrderRequest("b", "BBB", "buy", 1, 100),
    ]
    task = asyncio.create_task(placer.place_all(orders))
    await started.wait()
    await placer.shutdown()
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
    assert recorded[0]["event"] == "order_placed"
    assert recorded[-1]["event"] == "batch_shutdown"
    assert recorded[-1]["placed"] == ["a"]


async def test_second_worker_runs_no_jobs() -> None:
    ran: list[str] = []
    lock = MemoryLeaderLock()

    async def start() -> None:
        ran.append("jobs")

    assert await run_if_leader(lock, start) is True
    assert await run_if_leader(lock, start) is False
    assert ran == ["jobs"]


async def test_secret_roundtrip_and_breaker_row() -> None:
    from app.adapters.memory.repos import MemorySecretRepo

    clock = FakeClock(datetime(2026, 11, 10, tzinfo=UTC))
    store = SecretStore(MemorySecretRepo(), "test-secret-key")
    await store.put("dhan", "token-value", updated_at=clock.now_utc())
    assert await store.get("dhan") == "token-value"
    repo = MemoryProviderRepo()
    await repo.save(
        ProviderState(provider="angel", kind="data", breaker_state="open", opened_at=clock.now_utc())
    )
    loaded = await repo.get("angel")
    assert loaded is not None
    assert loaded.breaker_state == "open"


def test_cache_expires() -> None:
    clock = FakeClock(datetime(2026, 11, 10, tzinfo=UTC))
    cache = TTLCache(10, clock)
    cache.set("effective", "v1")
    assert cache.get("effective") == "v1"
    clock.advance(11)
    assert cache.get("effective") is None


async def test_limiter_acquire_without_wait_raises() -> None:
    clock = FakeClock(datetime(2026, 11, 10, tzinfo=UTC))
    bucket = TokenBucket(per_sec=1, burst=1, clock=clock)
    await bucket.acquire(wait=False)
    with pytest.raises(RateLimited):
        await bucket.acquire(wait=False)
    _ = timedelta
