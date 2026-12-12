"""Kill switch, mode, and daily caps. Enforced here, not only in the UI."""

from __future__ import annotations

from app.config.validators import checklist_green
from app.domain.ports import BrokerOrder, OrderRequest


class OrderBlocked(Exception):
    def __init__(self, reason: str) -> None:
        self.reason = reason
        super().__init__(reason)


class GuardedBroker:
    def __init__(self, inner: object, config_service: object, clock: object) -> None:
        self._inner = inner
        self._config = config_service
        self._clock = clock
        self._day = None
        self._orders = 0
        self._paise = 0

    def _roll(self) -> None:
        today = self._clock.today_ist()
        if self._day != today:
            self._day = today
            self._orders = 0
            self._paise = 0

    async def get_order(self, client_order_id: str) -> BrokerOrder | None:
        return await self._inner.get_order(client_order_id)

    async def cancel_order(self, client_order_id: str) -> BrokerOrder:
        return await self._inner.cancel_order(client_order_id)

    async def modify_order(self, client_order_id: str, limit_price_paise: int) -> BrokerOrder:
        cfg = await self._config.effective()
        if cfg.risk.kill_switch:
            raise OrderBlocked("kill_switch")
        return await self._inner.modify_order(client_order_id, limit_price_paise)

    async def place_order(self, order: OrderRequest) -> BrokerOrder:
        cfg = await self._config.effective()
        if cfg.risk.kill_switch:
            raise OrderBlocked("kill_switch")
        if cfg.risk.mode == "live":
            if cfg.broker.active == "paper" or not checklist_green(cfg):
                raise OrderBlocked("live_checklist")
        self._roll()
        notional = order.qty * order.limit_price_paise
        single_cap = cfg.risk.max_single_order_inr * 100
        day_cap = cfg.risk.max_inr_per_day * 100
        if notional > single_cap:
            raise OrderBlocked("max_single_order")
        if self._orders >= cfg.risk.max_orders_per_day:
            raise OrderBlocked("max_orders_per_day")
        if self._paise + notional > day_cap:
            raise OrderBlocked("max_inr_per_day")
        filled = await self._inner.place_order(order)
        self._orders += 1
        self._paise += notional
        return filled
