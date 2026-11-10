from datetime import UTC, datetime, timedelta

import pytest

from app.adapters.broker.guarded import GuardedBroker, OrderBlocked
from app.adapters.broker.paper import PaperBroker
from app.adapters.broker.stubs import DhanBroker, GrowwBroker, KiteBroker
from app.adapters.data.chain import ChainedMarketData, NoFreshQuote
from app.adapters.data.fake import FakeMarketData
from app.adapters.memory.repos import MemoryProviderRepo
from app.application.orders import place_idempotent
from app.config.models import AppConfig
from app.core.clock import FakeClock
from app.core.ids import client_order_id
from app.core.resilience.breaker import BreakerPolicy, CircuitBreaker
from app.domain.ports import OrderRequest, Quote


class _Config:
    def __init__(self, cfg: AppConfig) -> None:
        self.cfg = cfg

    async def effective(self) -> AppConfig:
        return self.cfg


def _order(symbol: str = "NIFTYBEES", qty: int = 1, price: int = 10000) -> OrderRequest:
    return OrderRequest(client_order_id(symbol, symbol, 1), symbol, "buy", qty, price)


async def test_paper_broker_fills_and_is_idempotent() -> None:
    broker = PaperBroker()
    order = _order()
    first = await place_idempotent(broker, order)
    second = await place_idempotent(broker, order)
    assert first.status == "filled"
    assert second == first
    assert await broker.get_order(order.client_order_id) == first


async def test_live_stubs_are_not_implemented() -> None:
    for broker in (DhanBroker(), KiteBroker(), GrowwBroker()):
        with pytest.raises(NotImplementedError):
            await broker.place_order(_order())


async def test_guard_blocks_kill_switch_mode_and_caps() -> None:
    clock = FakeClock(datetime(2026, 11, 10, 9, 0, tzinfo=UTC))
    cfg = AppConfig()
    cfg.risk.kill_switch = True
    guard = GuardedBroker(PaperBroker(), _Config(cfg), clock)
    with pytest.raises(OrderBlocked) as killed:
        await guard.place_order(_order())
    assert killed.value.reason == "kill_switch"

    cfg.risk.kill_switch = False
    cfg.risk.mode = "live"
    cfg.broker.active = "dhan"
    with pytest.raises(OrderBlocked) as live:
        await guard.place_order(_order())
    assert live.value.reason == "live_checklist"

    cfg.risk.mode = "paper"
    cfg.broker.active = "paper"
    cfg.risk.max_single_order_inr = 1
    with pytest.raises(OrderBlocked) as cap:
        await guard.place_order(_order(price=10_000))
    assert cap.value.reason == "max_single_order"


async def test_chain_failsover_and_refuses_stale_quotes() -> None:
    clock = FakeClock(datetime(2026, 11, 10, 9, 0, tzinfo=UTC))
    fresh = Quote("NIFTYBEES", 25000, clock.now_utc())
    stale = Quote("NIFTYBEES", 24000, clock.now_utc() - timedelta(seconds=500))
    events: list[tuple[str, str]] = []
    chain = ChainedMarketData(
        [FakeMarketData({}, name="angel", fail=True), FakeMarketData({"NIFTYBEES": fresh}, name="fyers")],
        freshness_sec=120,
        clock=clock,
        on_failover=lambda name, reason: events.append((name, reason)),
        max_attempts=1,
    )
    quote = await chain.quote("NIFTYBEES")
    assert quote.price_paise == 25000
    assert events[0][0] == "angel"

    stale_chain = ChainedMarketData(
        [FakeMarketData({"NIFTYBEES": stale}, name="angel")],
        freshness_sec=120,
        clock=clock,
        on_failover=lambda *_args: None,
        max_attempts=1,
    )
    with pytest.raises(NoFreshQuote):
        await stale_chain.quote("NIFTYBEES")


async def test_open_breaker_is_stored_on_the_provider() -> None:
    clock = FakeClock(datetime(2026, 11, 10, 9, 0, tzinfo=UTC))
    repo = MemoryProviderRepo()
    breaker = CircuitBreaker(
        "angel",
        BreakerPolicy(failure_threshold=1, window_sec=60, cooldown_sec=60, probe_calls=1),
        clock,
    )
    chain = ChainedMarketData(
        [FakeMarketData({}, name="angel", fail=True)],
        freshness_sec=120,
        clock=clock,
        on_failover=lambda *_args: None,
        max_attempts=1,
        breakers={"angel": breaker},
        provider_repo=repo,
    )
    with pytest.raises(NoFreshQuote):
        await chain.quote("NIFTYBEES")
    stored = await repo.get("angel")
    assert stored is not None
    assert stored.breaker_state == "open"


def test_client_order_id_includes_attempt() -> None:
    assert client_order_id("d1", "NIFTYBEES", 2) == "d1:NIFTYBEES:2"
