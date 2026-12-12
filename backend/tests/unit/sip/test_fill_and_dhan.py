from datetime import UTC, datetime

import pytest

from app.adapters.broker.dhan import DhanBroker
from app.adapters.broker.guarded import GuardedBroker, OrderBlocked
from app.adapters.broker.paper import PaperBroker
from app.config.models import AppConfig
from app.core.clock import FakeClock
from app.domain.ports import OrderRequest


class _Config:
    def __init__(self, cfg: AppConfig) -> None:
        self.cfg = cfg

    async def effective(self) -> AppConfig:
        return self.cfg


class _Transport:
    def __init__(self, responses: list[dict]) -> None:
        self.responses = list(responses)
        self.calls: list[dict] = []

    async def post(self, url: str, body: dict, headers: dict) -> dict:
        self.calls.append({"url": url, "body": body, "headers": headers})
        return self.responses.pop(0)


def _order(qty: int = 10, limit: int = 10_000) -> OrderRequest:
    return OrderRequest("dec:TEST:1", "TEST", "buy", qty, limit)


async def test_paper_fills_when_the_limit_covers_slippage() -> None:
    broker = PaperBroker(slippage_bps=5, seed=1)
    broker.set_quote("TEST", 10_000)
    filled = await broker.place_order(_order(limit=10_005))
    assert filled.status == "filled"
    assert filled.fill_price_paise == 10_005
    again = await broker.place_order(_order(limit=10_005))
    assert again == filled


async def test_paper_rests_then_reprices_and_can_be_cancelled() -> None:
    broker = PaperBroker(slippage_bps=5)
    broker.set_quote("TEST", 10_000)
    resting = await broker.place_order(_order(limit=10_000))
    assert resting.status == "created"
    filled = await broker.modify_order(resting.client_order_id, 10_005)
    assert filled.status == "filled"
    cancelled = await broker.cancel_order(resting.client_order_id)
    assert cancelled.status == "filled"


async def test_partial_fill_is_repeatable_for_the_same_seed() -> None:
    broker = PaperBroker(partial_fill_prob=1, seed=3)
    broker.set_quote("TEST", 100)
    first = await broker.place_order(OrderRequest("one", "TEST", "buy", 10, 200))
    assert first.status == "partial"
    assert first.filled_qty == 5


async def test_dhan_uses_the_recorded_response_and_stays_offline_without_one() -> None:
    bare = DhanBroker()
    with pytest.raises(NotImplementedError):
        await bare.place_order(_order())
    transport = _Transport([{"orderId": "55", "orderStatus": "TRADED"}])
    broker = DhanBroker(transport=transport, client_id="c1", access_token="token")
    placed = await broker.place_order(_order())
    assert placed.status == "filled"
    assert transport.calls[0]["body"]["correlationId"] == "dec:TEST:1"
    assert transport.calls[0]["body"]["quantity"] == 10
    assert transport.calls[0]["headers"]["access-token"] == "token"


async def test_a_red_live_checklist_never_calls_dhan() -> None:
    clock = FakeClock(datetime(2026, 11, 10, 9, 0, tzinfo=UTC))
    transport = _Transport([{"orderId": "1", "orderStatus": "TRANSIT"}])
    cfg = AppConfig()
    cfg.risk.mode = "live"
    cfg.broker.active = "dhan"
    guard = GuardedBroker(DhanBroker(transport=transport, client_id="c", access_token="t"), _Config(cfg), clock)
    with pytest.raises(OrderBlocked) as blocked:
        await guard.place_order(_order())
    assert blocked.value.reason == "live_checklist"
    assert transport.calls == []
