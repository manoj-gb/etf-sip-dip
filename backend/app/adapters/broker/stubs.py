"""Live broker contracts. Order placement stays unimplemented until a transport is injected."""

from __future__ import annotations

from app.adapters.broker.dhan import DhanBroker
from app.domain.ports import BrokerOrder, OrderRequest

__all__ = ["DhanBroker", "GrowwBroker", "KiteBroker"]


class _StubBroker:
    def __init__(self, name: str) -> None:
        self.name = name

    async def place_order(self, order: OrderRequest) -> BrokerOrder:
        raise NotImplementedError(f"{self.name} order adapter is not implemented")

    async def get_order(self, client_order_id: str) -> BrokerOrder | None:
        raise NotImplementedError(f"{self.name} order adapter is not implemented")

    async def cancel_order(self, client_order_id: str) -> BrokerOrder:
        raise NotImplementedError(f"{self.name} order adapter is not implemented")

    async def modify_order(self, client_order_id: str, limit_price_paise: int) -> BrokerOrder:
        raise NotImplementedError(f"{self.name} order adapter is not implemented")


def KiteBroker() -> _StubBroker:
    return _StubBroker("kite")


def GrowwBroker() -> _StubBroker:
    return _StubBroker("groww")
