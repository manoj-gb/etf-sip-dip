"""Holdings from open lots and a mark price."""

from __future__ import annotations

from dataclasses import dataclass

from app.domain.ledger.lots import Lot


@dataclass(frozen=True)
class Holding:
    etf: str
    qty: int
    avg_cost_paise: int
    invested_paise: int
    market_value_paise: int
    unrealised_paise: int


def holding_for(lots: list[Lot], etf: str, price_paise: int) -> Holding:
    open_lots = [lot for lot in lots if lot.etf == etf and lot.remaining_qty > 0]
    qty = sum(lot.remaining_qty for lot in open_lots)
    invested = sum(lot.remaining_qty * lot.cost_price_paise for lot in open_lots)
    avg = invested // qty if qty else 0
    market = qty * price_paise
    return Holding(etf, qty, avg, invested, market, market - invested)
