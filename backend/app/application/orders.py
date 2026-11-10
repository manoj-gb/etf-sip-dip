"""Idempotent placement and shutdown that records a partial batch."""

from __future__ import annotations

from collections.abc import Awaitable, Callable

from app.core.ids import client_order_id
from app.domain.ports import BrokerOrder, BrokerPort, OrderRequest


async def place_idempotent(broker: BrokerPort, order: OrderRequest) -> BrokerOrder:
    existing = await broker.get_order(order.client_order_id)
    if existing is not None:
        return existing
    return await broker.place_order(order)


def make_client_order_id(decision_id: str, symbol: str, attempt: int) -> str:
    return client_order_id(decision_id, symbol, attempt)


class BatchPlacer:
    """Places orders one by one and always leaves a record if shutdown interrupts a batch."""

    def __init__(
        self,
        place: Callable[[OrderRequest], Awaitable[BrokerOrder]],
        record: Callable[[dict], Awaitable[None]],
    ) -> None:
        self._place = place
        self._record = record
        self._stopped = False
        self.placed_ids: list[str] = []
        self.inflight = False

    async def place_all(self, orders: list[OrderRequest]) -> list[BrokerOrder]:
        placed: list[BrokerOrder] = []
        self.inflight = True
        try:
            for order in orders:
                if self._stopped:
                    await self._record({"event": "batch_aborted", "placed": list(self.placed_ids)})
                    return placed
                filled = await self._place(order)
                self.placed_ids.append(filled.client_order_id)
                placed.append(filled)
                await self._record({"event": "order_placed", "client_order_id": filled.client_order_id})
            return placed
        finally:
            self.inflight = False

    async def shutdown(self) -> None:
        self._stopped = True
        if self.inflight or self.placed_ids:
            await self._record({"event": "batch_shutdown", "placed": list(self.placed_ids)})
