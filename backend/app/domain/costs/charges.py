"""Itemised delivery charges. Each component rounds to paise on its own."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

from app.domain.costs.schedule import CostSchedule

PAISE_PER_CRORE = 1_000_000_000


@dataclass(frozen=True)
class ChargeBreakdown:
    brokerage_paise: int
    stt_paise: int
    stamp_paise: int
    exchange_paise: int
    sebi_paise: int
    gst_paise: int
    dp_paise: int
    total_paise: int


def _paise(value: Decimal) -> int:
    return int(value.quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def _pct(value_paise: int, rate: Decimal) -> int:
    return _paise(Decimal(value_paise) * rate)


def _brokerage(value_paise: int, schedule: CostSchedule) -> int:
    pct_part = _pct(value_paise, schedule.brokerage_delivery_pct)
    flat = schedule.brokerage_delivery_flat_paise
    if schedule.brokerage_delivery_pct == 0 and flat == 0:
        return 0
    if schedule.brokerage_delivery_pct == 0:
        raw = flat
    elif flat == 0:
        raw = pct_part
    else:
        raw = min(pct_part, flat)
    if raw == 0:
        return 0
    return max(raw, schedule.brokerage_min_paise)


def charges(side: str, value_paise: int, schedule: CostSchedule) -> ChargeBreakdown:
    if side not in {"buy", "sell"}:
        raise ValueError(side)
    if value_paise < 0:
        raise ValueError("value must be >= 0")
    brokerage = _brokerage(value_paise, schedule)
    stt_rate = schedule.stt_buy_pct if side == "buy" else schedule.stt_sell_pct
    stt = _pct(value_paise, stt_rate)
    stamp = _pct(value_paise, schedule.stamp_buy_pct) if side == "buy" else 0
    exchange = _pct(value_paise, schedule.exchange_pct)
    sebi = _paise(Decimal(value_paise) * Decimal(schedule.sebi_per_crore_paise) / Decimal(PAISE_PER_CRORE))
    gst = _paise(Decimal(brokerage + exchange + sebi) * schedule.gst_pct)
    dp = schedule.dp_charge_sell_paise if side == "sell" else 0
    total = brokerage + stt + stamp + exchange + sebi + gst + dp
    return ChargeBreakdown(brokerage, stt, stamp, exchange, sebi, gst, dp, total)
