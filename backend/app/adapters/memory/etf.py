"""In-memory ETF universe. Postgres is the system of record when STORAGE=postgres."""

from __future__ import annotations

from dataclasses import replace
from datetime import datetime
from decimal import Decimal

from app.application.etf.presets import PRESETS
from app.domain.etf.stored import (
    BasketLeg,
    IngestRun,
    SavedScreen,
    StoredBar,
    StoredEtf,
    StoredFundamental,
    StoredIndexPoint,
    StoredNav,
)


class MemoryEtfRepo:
    def __init__(self, *, created_at: datetime | None = None) -> None:
        self.etfs: dict[str, StoredEtf] = {}
        self.bars: dict[str, dict] = {}
        self.navs: dict[str, StoredNav] = {}
        self.fundamentals: dict[str, StoredFundamental] = {}
        self.indexes: dict[str, dict] = {}
        self.snapshots: dict[str, tuple] = {}
        self.runs: list[IngestRun] = []
        self.saved: list[SavedScreen] = []
        self.basket: dict[str, BasketLeg] = {}
        self._screen_clock = created_at
        for preset in PRESETS:
            self.saved.append(
                SavedScreen(
                    id=len(self.saved) + 1,
                    name=preset["name"],
                    filters=preset["filters"],
                    sort=preset["sort"],
                    is_preset=True,
                    created_at=created_at or datetime.min,
                )
            )

    async def list_etfs(self) -> list[StoredEtf]:
        return sorted(self.etfs.values(), key=lambda row: row.symbol)

    async def upsert_etfs(self, rows: list[StoredEtf]) -> None:
        for row in rows:
            self.etfs[row.symbol] = row

    async def upsert_bars(self, rows: list[StoredBar]) -> None:
        for row in rows:
            self.bars.setdefault(row.symbol, {})[row.trading_date] = row

    async def bars_for(self, symbol: str) -> list[StoredBar]:
        return sorted(self.bars.get(symbol, {}).values(), key=lambda row: row.trading_date)

    async def all_bars(self) -> dict[str, list[StoredBar]]:
        return {symbol: await self.bars_for(symbol) for symbol in self.bars}

    async def upsert_nav(self, row: StoredNav) -> None:
        current = self.navs.get(row.symbol)
        if current is None or row.trading_date >= current.trading_date:
            self.navs[row.symbol] = row

    async def latest_navs(self) -> dict[str, StoredNav]:
        return dict(self.navs)

    async def upsert_fundamental(self, row: StoredFundamental) -> None:
        current = self.fundamentals.get(row.symbol)
        if current is None or row.as_of >= current.as_of:
            aum = row.aum_inr if row.aum_inr is not None else (current.aum_inr if current else None)
            expense = (
                row.expense_ratio_pct
                if row.expense_ratio_pct is not None
                else (current.expense_ratio_pct if current else None)
            )
            source = (
                row.source
                if row.expense_ratio_pct is not None or row.aum_inr is not None
                else (current.source if current else row.source)
            )
            self.fundamentals[row.symbol] = replace(row, aum_inr=aum, expense_ratio_pct=expense, source=source)

    async def latest_fundamentals(self) -> dict[str, StoredFundamental]:
        return dict(self.fundamentals)

    async def upsert_index(self, points: list[StoredIndexPoint]) -> None:
        for point in points:
            self.indexes.setdefault(point.name, {})[point.trading_date] = point

    async def index_points(self, name: str) -> list[StoredIndexPoint]:
        return sorted(self.indexes.get(name, {}).values(), key=lambda row: row.trading_date)

    async def save_snapshot(self, symbol: str, as_of, metrics: dict) -> None:
        self.snapshots[symbol] = (as_of, metrics)

    async def latest_snapshots(self) -> dict[str, tuple]:
        return dict(self.snapshots)

    async def add_ingest(self, run: IngestRun) -> IngestRun:
        stored = replace(run, id=len(self.runs) + 1)
        self.runs.append(stored)
        return stored

    async def ingest_runs(self) -> list[IngestRun]:
        return list(reversed(self.runs))

    async def screens(self) -> list[SavedScreen]:
        return list(self.saved)

    async def add_screen(self, screen: SavedScreen) -> SavedScreen:
        stored = replace(screen, id=len(self.saved) + 1, is_preset=False)
        self.saved.append(stored)
        return stored

    async def update_screen(self, screen_id: int, *, name: str, filters: dict, sort: dict | None) -> str:
        for index, screen in enumerate(self.saved):
            if screen.id != screen_id:
                continue
            if screen.is_preset:
                return "preset"
            self.saved[index] = replace(screen, name=name, filters=filters, sort=sort)
            return "updated"
        return "missing"

    async def delete_screen(self, screen_id: int) -> str:
        for index, screen in enumerate(self.saved):
            if screen.id != screen_id:
                continue
            if screen.is_preset:
                return "preset"
            del self.saved[index]
            return "deleted"
        return "missing"

    async def add_basket(self, symbol: str, added_at: datetime) -> None:
        if symbol in self.basket:
            return
        self.basket[symbol] = BasketLeg(symbol, Decimal(0), added_at)

    async def basket_legs(self) -> list[BasketLeg]:
        return sorted(self.basket.values(), key=lambda leg: leg.symbol)

    async def refresh_metrics_view(self) -> None:
        return None
