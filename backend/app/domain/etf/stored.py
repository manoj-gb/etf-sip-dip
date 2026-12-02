"""Records the universe repository stores. No I/O."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal


@dataclass(frozen=True)
class StoredEtf:
    symbol: str
    isin: str
    name: str
    amc: str
    category: str
    underlying_index: str
    listing_date: date | None
    status: str
    category_override: bool = False


@dataclass(frozen=True)
class StoredBar:
    symbol: str
    trading_date: date
    open: Decimal
    high: Decimal
    low: Decimal
    close: Decimal
    adj_close: Decimal
    volume: int
    traded_value: Decimal
    source: str


@dataclass(frozen=True)
class StoredNav:
    symbol: str
    trading_date: date
    inav: Decimal | None
    nav_eod: Decimal | None
    source: str


@dataclass(frozen=True)
class StoredFundamental:
    symbol: str
    as_of: date
    aum_inr: Decimal | None
    expense_ratio_pct: Decimal | None
    source: str


@dataclass(frozen=True)
class StoredIndexPoint:
    name: str
    trading_date: date
    close: Decimal | None
    tri_close: Decimal | None
    source: str


@dataclass(frozen=True)
class IngestRun:
    id: int
    source: str
    trading_date: date
    status: str
    rows: int
    error: str | None
    started_at: datetime
    finished_at: datetime | None


@dataclass(frozen=True)
class SavedScreen:
    id: int
    name: str
    filters: dict
    sort: dict | None
    is_preset: bool
    created_at: datetime


@dataclass(frozen=True)
class BasketLeg:
    symbol: str
    target_weight: Decimal
    added_at: datetime
