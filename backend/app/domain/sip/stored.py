"""Records the SIP repositories store."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal


@dataclass(frozen=True)
class Allocation:
    symbol: str
    target_weight: Decimal
    min_weight: Decimal
    max_weight: Decimal


@dataclass
class Plan:
    id: int
    name: str
    status: str
    monthly_budget_paise: int
    start_date: date | None
    end_date: date | None
    config_version: int | None
    created_at: datetime
    allocations: tuple[Allocation, ...]
    pending_budget_paise: int | None = None
    pending_allocations: tuple[Allocation, ...] | None = None
    pending_effective: date | None = None


@dataclass
class MonthState:
    plan_id: int
    month: str
    budget_paise: int
    deployed_paise: int
    trading_days: int


@dataclass
class StoredDecision:
    id: str
    plan_id: int
    trading_date: date
    verdict: str
    reasons: list
    snapshot: dict
    per_etf: list
    carry_before: dict
    carry_after: dict
    model_votes: list
    config_version: int | None
    evaluated_at: datetime
    replay_status: str = "unreplayed"


@dataclass
class StoredOrder:
    id: str
    decision_id: str
    plan_id: int
    symbol: str
    side: str
    qty: int
    limit_price_paise: int
    status: str
    broker: str
    client_order_id: str
    attempt: int
    from_carry_paise: int
    pull_paise: int
    spend_paise: int
    carry_bucket: str
    product: str = "CNC"
    order_type: str = "limit"
    placed_at: datetime | None = None
    closed_at: datetime | None = None


@dataclass
class StoredFill:
    id: int
    order_id: str
    qty: int
    price_paise: int
    ts: datetime
    broker_trade_id: str


@dataclass
class StoredCharge:
    fill_id: int
    brokerage_paise: int
    stt_paise: int
    stamp_paise: int
    exchange_paise: int
    sebi_paise: int
    gst_paise: int
    dp_paise: int
    total_paise: int
    schedule_name: str


@dataclass
class StoredLot:
    id: int
    symbol: str
    fill_id: int
    open_qty: int
    remaining_qty: int
    cost_price_paise: int
    acquired: date


@dataclass
class StoredCash:
    id: int
    plan_id: int
    type: str
    symbol: str | None
    amount_paise: int
    balance_after_paise: int
    decision_id: str | None
    ref: str
    ts: datetime
