"""ETF universe records. Parsers return these; nothing here touches the network or the database."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal


@dataclass(frozen=True)
class EtfListing:
    symbol: str
    isin: str
    name: str
    listing_date: date | None
    underlying_index: str
    asset_class: str
    source: str


@dataclass(frozen=True)
class DailyBar:
    symbol: str
    trading_date: date
    open: Decimal
    high: Decimal
    low: Decimal
    close: Decimal
    volume: int
    traded_value: Decimal
    isin: str | None
    series: str
    source: str


@dataclass(frozen=True)
class NavRecord:
    scheme_code: str
    isin: str | None
    name: str
    plan: str | None
    option: str | None
    amc: str | None
    nav: Decimal
    as_of: date
    source: str


@dataclass(frozen=True)
class ExpenseRecord:
    scheme_name: str
    as_of: date
    regular_ter_pct: Decimal | None
    direct_ter_pct: Decimal | None
    source: str


@dataclass(frozen=True)
class FundamentalRecord:
    symbol: str
    as_of: date
    aum_inr: Decimal | None
    expense_ratio_pct: Decimal | None
    source: str


@dataclass(frozen=True)
class IndexPoint:
    name: str
    trading_date: date
    close: Decimal | None
    tri_close: Decimal | None
    source: str


@dataclass(frozen=True)
class BrokerInstrument:
    symbol: str
    exchange: str
    series: str
    instrument_type: str
    name: str
    source: str
