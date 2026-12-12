"""Cost schedules used when the database seed is not loaded (memory mode and tests)."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True)
class CostSchedule:
    broker: str
    brokerage_delivery_pct: Decimal
    brokerage_delivery_flat_paise: int
    brokerage_min_paise: int
    stt_buy_pct: Decimal
    stt_sell_pct: Decimal
    stamp_buy_pct: Decimal
    exchange_pct: Decimal
    sebi_per_crore_paise: int
    gst_pct: Decimal
    dp_charge_sell_paise: int


def _schedule(
    broker: str,
    brokerage_pct: str,
    flat_paise: int,
    min_paise: int,
    dp_paise: int,
) -> CostSchedule:
    return CostSchedule(
        broker=broker,
        brokerage_delivery_pct=Decimal(brokerage_pct),
        brokerage_delivery_flat_paise=flat_paise,
        brokerage_min_paise=min_paise,
        stt_buy_pct=Decimal("0.001"),
        stt_sell_pct=Decimal("0.001"),
        stamp_buy_pct=Decimal("0.00015"),
        exchange_pct=Decimal("0.00003"),
        sebi_per_crore_paise=1000,
        gst_pct=Decimal("0.18"),
        dp_charge_sell_paise=dp_paise,
    )


SCHEDULES: dict[str, CostSchedule] = {
    "dhan": _schedule("dhan", "0", 0, 0, 1475),
    "zerodha": _schedule("zerodha", "0", 0, 0, 1534),
    "groww": _schedule("groww", "0.001", 2000, 500, 2360),
    "angel": _schedule("angel", "0.001", 2000, 500, 2360),
}


def schedule_for(name: str) -> CostSchedule:
    try:
        return SCHEDULES[name]
    except KeyError as exc:
        raise KeyError(name) from exc
