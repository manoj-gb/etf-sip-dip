"""Dhan order adapter. It does nothing until a transport is injected, so tests never hit the network."""

from __future__ import annotations

from app.domain.money import paise_to_inr
from app.domain.ports import BrokerOrder, OrderRequest

_STATUS = {
    "TRANSIT": "placed",
    "PENDING": "placed",
    "TRADED": "filled",
    "PART_TRADED": "partial",
    "CANCELLED": "cancelled",
    "REJECTED": "rejected",
}


class DhanBroker:
    name = "dhan"

    def __init__(
        self, transport: object | None = None, client_id: str = "", access_token: str = "", base_url: str = ""
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._transport = transport
        self._client_id = client_id
        self._access_token = access_token
        self._orders: dict[str, BrokerOrder] = {}
        self._broker_ids: dict[str, str] = {}

    def _headers(self) -> dict[str, str]:
        return {"access-token": self._access_token, "client-id": self._client_id}

    async def _post(self, url: str, body: dict) -> dict:
        if self._transport is None:
            raise NotImplementedError("dhan order adapter is not implemented")
        payload = await self._transport.post(url, body, self._headers())
        assert isinstance(payload, dict)
        return payload

    async def place_order(self, order: OrderRequest) -> BrokerOrder:
        existing = self._orders.get(order.client_order_id)
        if existing is not None:
            return existing
        payload = await self._post(
            f"{self._base_url}/orders",
            {
                "dhanClientId": self._client_id,
                "correlationId": order.client_order_id,
                "transactionType": "BUY" if order.side == "buy" else "SELL",
                "exchangeSegment": "NSE_EQ",
                "productType": "CNC",
                "orderType": "LIMIT",
                "validity": "DAY",
                "securityId": order.symbol,
                "quantity": order.qty,
                "price": str(paise_to_inr(order.limit_price_paise)),
            },
        )
        status = _STATUS.get(str(payload.get("orderStatus", "TRANSIT")), "placed")
        filled_qty = order.qty if status == "filled" else 0
        stored = BrokerOrder(
            order.client_order_id,
            order.symbol,
            order.side,
            order.qty,
            order.limit_price_paise,
            status,
            filled_qty,
            order.limit_price_paise if filled_qty else None,
        )
        self._orders[order.client_order_id] = stored
        self._broker_ids[order.client_order_id] = str(payload.get("orderId", ""))
        return stored

    async def get_order(self, client_order_id: str) -> BrokerOrder | None:
        return self._orders.get(client_order_id)

    async def cancel_order(self, client_order_id: str) -> BrokerOrder:
        current = self._orders.get(client_order_id)
        if current is None:
            raise KeyError(client_order_id)
        broker_id = self._broker_ids.get(client_order_id, "")
        await self._post(f"{self._base_url}/orders/{broker_id}", {"action": "CANCEL"})
        from dataclasses import replace

        cancelled = replace(current, status="cancelled")
        self._orders[client_order_id] = cancelled
        return cancelled

    async def modify_order(self, client_order_id: str, limit_price_paise: int) -> BrokerOrder:
        current = self._orders.get(client_order_id)
        if current is None:
            raise KeyError(client_order_id)
        broker_id = self._broker_ids.get(client_order_id, "")
        await self._post(
            f"{self._base_url}/orders/{broker_id}",
            {"action": "MODIFY", "price": str(paise_to_inr(limit_price_paise)), "quantity": current.qty},
        )
        from dataclasses import replace

        modified = replace(current, limit_price_paise=limit_price_paise)
        self._orders[client_order_id] = modified
        return modified
