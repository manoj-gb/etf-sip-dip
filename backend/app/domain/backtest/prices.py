"""Decision-price proxy, index extension, and a hash of the series used."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import date
from decimal import ROUND_HALF_UP, Decimal


@dataclass(frozen=True)
class Bar:
    day: date
    symbol: str
    open_paise: int
    close_paise: int
    volume: int = 0
    traded_value_paise: int = 0
    intraday_paise: int | None = None


def decision_price(
    open_paise: int,
    close_paise: int,
    proxy: str,
    blend: Decimal,
    *,
    intraday_paise: int | None = None,
) -> int:
    if proxy == "open_close_blend":
        value = Decimal(open_paise) + blend * Decimal(close_paise - open_paise)
        return int(value.to_integral_value(rounding=ROUND_HALF_UP))
    if proxy == "intraday":
        return close_paise if intraday_paise is None else intraday_paise
    return close_paise


def reference_paise(kind: str, prior: tuple[Bar, ...] | list[Bar], today: Bar, sma_n: int) -> int | None:
    if kind == "prev_close":
        return None if not prior else prior[-1].close_paise
    if kind == "open":
        return today.open_paise
    if kind == "vwap":
        if not prior or prior[-1].volume <= 0:
            return None
        value = Decimal(prior[-1].traded_value_paise) / Decimal(prior[-1].volume)
        return int(value.to_integral_value(rounding=ROUND_HALF_UP))
    window = list(prior)[-sma_n:]
    if len(window) < sma_n:
        return None
    total = sum(bar.close_paise for bar in window)
    return int(Decimal(total) / Decimal(len(window)))


def extend_bars(
    bars: list[Bar],
    index_closes: list[tuple[date, int]],
    start: date,
    enabled: bool,
) -> tuple[list[Bar], bool]:
    """Scale the index onto the first real close when the listing starts late."""
    if not enabled or not bars or bars[0].day <= start:
        return bars, False
    earlier = [(day, price) for day, price in index_closes if start <= day < bars[0].day and price > 0]
    if not earlier:
        return bars, False
    anchor_index = next((price for day, price in index_closes if day == bars[0].day and price > 0), earlier[-1][1])
    if anchor_index <= 0:
        return bars, False
    anchor = Decimal(bars[0].close_paise)
    synthetic: list[Bar] = []
    for day, level in earlier:
        close = int((anchor * Decimal(level) / Decimal(anchor_index)).to_integral_value(rounding=ROUND_HALF_UP))
        synthetic.append(Bar(day, bars[0].symbol, close, max(close, 1)))
    return synthetic + bars, True


def series_hash(bars: list[Bar]) -> str:
    rows = [
        [bar.day.isoformat(), bar.symbol, bar.open_paise, bar.close_paise, bar.volume, bar.traded_value_paise]
        for bar in sorted(bars, key=lambda item: (item.day, item.symbol))
    ]
    raw = json.dumps(rows, separators=(",", ":"))
    return hashlib.sha256(raw.encode()).hexdigest()


def by_day(bars: list[Bar]) -> list[tuple[date, dict[str, Bar]]]:
    grouped: dict[date, dict[str, Bar]] = {}
    for bar in bars:
        grouped.setdefault(bar.day, {})[bar.symbol] = bar
    return sorted(grouped.items())
