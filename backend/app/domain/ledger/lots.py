"""FIFO lots. Oldest acquired date, then id, is sold first."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class Lot:
    id: int
    etf: str
    open_qty: int
    remaining_qty: int
    cost_price_paise: int
    acquired: date


def open_lot(lots: list[Lot], etf: str, qty: int, cost_price_paise: int, acquired: date) -> list[Lot]:
    next_id = max((lot.id for lot in lots), default=0) + 1
    return lots + [Lot(next_id, etf, qty, qty, cost_price_paise, acquired)]


def sell_fifo(lots: list[Lot], etf: str, qty: int) -> tuple[list[Lot], list[Lot]]:
    if qty < 0:
        raise ValueError("qty must be >= 0")
    ordered = sorted((lot for lot in lots if lot.etf == etf), key=lambda lot: (lot.acquired, lot.id))
    others = [lot for lot in lots if lot.etf != etf]
    left = qty
    kept: list[Lot] = []
    consumed: list[Lot] = []
    for lot in ordered:
        if left <= 0:
            kept.append(lot)
            continue
        take = min(lot.remaining_qty, left)
        left -= take
        consumed.append(
            Lot(lot.id, lot.etf, take, take, lot.cost_price_paise, lot.acquired)
        )
        remain = lot.remaining_qty - take
        if remain > 0:
            kept.append(Lot(lot.id, lot.etf, lot.open_qty, remain, lot.cost_price_paise, lot.acquired))
    if left > 0:
        raise ValueError("not enough units")
    return others + kept, consumed
