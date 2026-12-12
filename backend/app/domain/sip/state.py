"""Inputs and outputs of one trading day. Frozen so a replay can compare them."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True)
class Leg:
    symbol: str
    target_weight: Decimal
    min_weight: Decimal
    max_weight: Decimal
    ltp_paise: int | None
    quote_age_sec: int | None
    reference_paise: int | None
    premium_pct: Decimal | None = None
    holding_paise: int = 0
    tradable: bool = True


@dataclass(frozen=True)
class Tier:
    drop: Decimal
    deploy: Decimal
    pull_forward: Decimal


@dataclass(frozen=True)
class Rules:
    min_drop_pct: Decimal
    scope: str
    max_premium_pct: Decimal
    tiers: tuple[Tier, ...]
    max_deploy_paise: int | None
    max_carry_paise: int | None
    force_last_n: int
    min_order_paise: int
    fresh_sec: int
    min_quotes: int
    limit_offset_bps: int
    tilt: Decimal
    tolerance: Decimal
    rollover: bool
    index_drop_pct: Decimal | None
    gate_min_prob: Decimal
    gate_vote_rule: str


@dataclass(frozen=True)
class Vote:
    model: str
    mode: str
    probability: Decimal


@dataclass(frozen=True)
class DayInput:
    legs: tuple[Leg, ...]
    carry: tuple[tuple[str, int], ...]
    budget_paise: int
    deployed_paise: int
    accrued_paise: int
    remaining_days: int
    rules: Rules
    votes: tuple[Vote, ...] = ()
    force: bool = False
    manual_skip: bool = False


@dataclass(frozen=True)
class Reason:
    code: str
    message: str
    etf: str | None = None


@dataclass(frozen=True)
class OrderIntent:
    symbol: str
    qty: int
    limit_price_paise: int
    spend_paise: int
    from_carry_paise: int
    pull_paise: int


@dataclass(frozen=True)
class LegView:
    symbol: str
    ltp_paise: int | None
    reference_paise: int | None
    drop_pct: Decimal | None
    premium_pct: Decimal | None
    amount_paise: int
    units: int
    limit_price_paise: int | None


@dataclass(frozen=True)
class DayResult:
    verdict: str
    reasons: tuple[Reason, ...]
    per_etf: tuple[LegView, ...]
    orders: tuple[OrderIntent, ...]
    carry_before: tuple[tuple[str, int], ...]
    carry_after: tuple[tuple[str, int], ...]
    quota_paise: int
    pull_paise: int
    spent_paise: int
    accrued_paise: int
