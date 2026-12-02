"""Collapse daily bars into weekly or monthly candles."""

from __future__ import annotations

from decimal import Decimal

from app.domain.etf.stored import StoredBar


def aggregate_bars(bars: list[StoredBar], interval: str) -> list[StoredBar]:
    ordered = sorted(bars, key=lambda bar: bar.trading_date)
    if interval == "1d":
        return ordered
    grouped: dict[tuple, list[StoredBar]] = {}
    for bar in ordered:
        if interval == "1w":
            key = bar.trading_date.isocalendar()[:2]
        elif interval == "1m":
            key = (bar.trading_date.year, bar.trading_date.month)
        else:
            raise ValueError(interval)
        grouped.setdefault(key, []).append(bar)
    candles: list[StoredBar] = []
    for key in sorted(grouped):
        chunk = grouped[key]
        candles.append(
            StoredBar(
                symbol=chunk[-1].symbol,
                trading_date=chunk[-1].trading_date,
                open=chunk[0].open,
                high=max(bar.high for bar in chunk),
                low=min(bar.low for bar in chunk),
                close=chunk[-1].close,
                adj_close=chunk[-1].adj_close,
                volume=sum(bar.volume for bar in chunk),
                traded_value=sum((bar.traded_value for bar in chunk), start=Decimal(0)),
                source=chunk[-1].source,
            )
        )
    return candles
