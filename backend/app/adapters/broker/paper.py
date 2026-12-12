"""Simulated broker. A repeated client order id returns the original order.

Without a quote the order fills at its limit, which keeps the foundation tests stable.
With a quote, the fill price is the quote plus slippage, and only if the limit covers it.
"""

from __future__ import annotations

import random
from dataclasses import replace

from app.domain.ports import BrokerOrder, OrderRequest
from app.domain.sip.sizing import limit_price


class PaperBroker:
    name = "paper"

    def __init__(self, slippage_bps: int = 0, partial_fill_prob: float = 0, seed: int = 1) -> None:
        self.slippage_bps = slippage_bps
        self.partial_fill_prob = partial_fill_prob
        self.seed = seed
        self._orders: dict[str, BrokerOrder] = {}
        self._quotes: dict[str, int] = {}

    def set_quote(self, symbol: str, price_paise: int) -> None:
        self._quotes[symbol] = price_paise

    def _slipped(self, symbol: str) -> int | None:
        quote = self._quotes.get(symbol)
        if quote is None:
            return None
        return limit_price(quote, self.slippage_bps)

    def _filled_qty(self, order: OrderRequest) -> int:
        if self.partial_fill_prob <= 0 or order.qty <= 1:
            return order.qty
        draw = random.Random(f"{self.seed}:{order.client_order_id}").random()
        if draw < self.partial_fill_prob:
            return max(1, order.qty // 2)
        return order.qty

    def _judge(self, order: OrderRequest) -> BrokerOrder:
        slipped = self._slipped(order.symbol)
        if slipped is None:
            return BrokerOrder(
                order.client_order_id,
                order.symbol,
                order.side,
                order.qty,
                order.limit_price_paise,
                "filled",
                order.qty,
                order.limit_price_paise,
            )
        if order.limit_price_paise < slipped or order.qty <= 0:
            return BrokerOrder(
                order.client_order_id,
                order.symbol,
                order.side,
                order.qty,
                order.limit_price_paise,
                "created",
                0,
                None,
            )
        qty = self._filled_qty(order)
        status = "partial" if qty < order.qty else "filled"
        return BrokerOrder(
            order.client_order_id,
            order.symbol,
            order.side,
            order.qty,
            order.limit_price_paise,
            status,
            qty,
            slipped,
        )

    async def get_order(self, client_order_id: str) -> BrokerOrder | None:
        return self._orders.get(client_order_id)

    async def place_order(self, order: OrderRequest) -> BrokerOrder:
        existing = self._orders.get(order.client_order_id)
        if existing is not None:
            return existing
        filled = self._judge(order)
        self._orders[order.client_order_id] = filled
        return filled

    async def cancel_order(self, client_order_id: str) -> BrokerOrder:
        current = self._orders.get(client_order_id)
        if current is None:
            raise KeyError(client_order_id)
        if current.status in {"filled", "cancelled", "rejected"}:
            return current
        cancelled = replace(current, status="cancelled")
        self._orders[client_order_id] = cancelled
        return cancelled

    async def modify_order(self, client_order_id: str, limit_price_paise: int) -> BrokerOrder:
        current = self._orders.get(client_order_id)
        if current is None:
            raise KeyError(client_order_id)
        if current.status != "created":
            return current
        revised = self._judge(
            OrderRequest(client_order_id, current.symbol, current.side, current.qty, limit_price_paise)
        )
        self._orders[client_order_id] = revised
        return revised
