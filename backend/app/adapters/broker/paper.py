"""Simulated broker. A repeated client order id returns the original fill."""

from __future__ import annotations

from app.domain.ports import BrokerOrder, OrderRequest


class PaperBroker:
    name = "paper"

    def __init__(self) -> None:
        self._orders: dict[str, BrokerOrder] = {}

    async def get_order(self, client_order_id: str) -> BrokerOrder | None:
        return self._orders.get(client_order_id)

    async def place_order(self, order: OrderRequest) -> BrokerOrder:
        existing = self._orders.get(order.client_order_id)
        if existing is not None:
            return existing
        filled = BrokerOrder(
            client_order_id=order.client_order_id,
            symbol=order.symbol,
            side=order.side,
            qty=order.qty,
            limit_price_paise=order.limit_price_paise,
            status="filled",
            filled_qty=order.qty,
        )
        self._orders[order.client_order_id] = filled
        return filled
