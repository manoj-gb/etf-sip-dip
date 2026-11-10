"""Live broker contracts. Order placement is intentionally not implemented."""

from __future__ import annotations

from app.domain.ports import BrokerOrder, OrderRequest


class _StubBroker:
    def __init__(self, name: str) -> None:
        self.name = name

    async def place_order(self, order: OrderRequest) -> BrokerOrder:
        raise NotImplementedError(f"{self.name} order adapter is not implemented")

    async def get_order(self, client_order_id: str) -> BrokerOrder | None:
        raise NotImplementedError(f"{self.name} order adapter is not implemented")


def DhanBroker() -> _StubBroker:
    return _StubBroker("dhan")


def KiteBroker() -> _StubBroker:
    return _StubBroker("kite")


def GrowwBroker() -> _StubBroker:
    return _StubBroker("groww")
