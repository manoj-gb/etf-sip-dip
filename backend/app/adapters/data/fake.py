"""Deterministic quotes for tests and the paper chain."""

from __future__ import annotations

from app.domain.ports import Quote


class FakeMarketData:
    def __init__(self, quotes: dict[str, Quote], name: str = "fake", fail: bool = False) -> None:
        self.quotes = quotes
        self.name = name
        self.fail = fail

    async def quote(self, symbol: str) -> Quote:
        if self.fail:
            raise ConnectionError(self.name)
        if symbol not in self.quotes:
            raise KeyError(symbol)
        return self.quotes[symbol]
