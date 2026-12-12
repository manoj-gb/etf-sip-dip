"""Ports. Adapters implement these; domain code does not import adapters."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Protocol


@dataclass(frozen=True)
class OrderRequest:
    client_order_id: str
    symbol: str
    side: str
    qty: int
    limit_price_paise: int


@dataclass(frozen=True)
class BrokerOrder:
    client_order_id: str
    symbol: str
    side: str
    qty: int
    limit_price_paise: int
    status: str
    filled_qty: int
    fill_price_paise: int | None = None


@dataclass(frozen=True)
class Quote:
    symbol: str
    price_paise: int
    as_of: datetime


class ClockPort(Protocol):
    def now_utc(self) -> datetime: ...

    def now_ist(self) -> datetime: ...

    def today_ist(self): ...


class BrokerPort(Protocol):
    async def place_order(self, order: OrderRequest) -> BrokerOrder: ...

    async def get_order(self, client_order_id: str) -> BrokerOrder | None: ...

    async def cancel_order(self, client_order_id: str) -> BrokerOrder: ...

    async def modify_order(self, client_order_id: str, limit_price_paise: int) -> BrokerOrder: ...


class MarketDataPort(Protocol):
    async def quote(self, symbol: str) -> Quote: ...


class NotifierPort(Protocol):
    async def send(self, event: str, message: str) -> None: ...


class ModelPort(Protocol):
    """Interface only in foundation. Implementations arrive with the ML lab."""

    async def predict(self, features: dict) -> dict: ...
