"""Postgres ETF universe. Screening still uses the same Python filter as memory mode."""

from __future__ import annotations

from datetime import UTC, datetime, time
from decimal import Decimal

from sqlalchemy import select, text
from sqlalchemy.dialects.postgresql import insert as pg_insert

from app.adapters.db.etf_models import (
    BasketDraftRow,
    EtfBarRow,
    EtfFundamentalRow,
    EtfNavRow,
    EtfRow,
    EtfSnapshotRow,
    IndexDailyRow,
    IndexRow,
    IngestRunRow,
    SavedScreenRow,
)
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

_EOD = time(0, 0)


class PgEtfRepo:
    def __init__(self, session_factory: object) -> None:
        self._sf = session_factory

    async def list_etfs(self) -> list[StoredEtf]:
        async with self._sf() as session:
            rows = (await session.execute(select(EtfRow).order_by(EtfRow.symbol))).scalars().all()
            names = await self._index_names(session)
            return [_etf(row, names.get(row.underlying_index_id, "")) for row in rows]

    async def upsert_etfs(self, rows: list[StoredEtf]) -> None:
        async with self._sf() as session:
            for row in rows:
                index_id = await self._index_id(session, row.underlying_index)
                current = (
                    await session.execute(select(EtfRow).where(EtfRow.symbol == row.symbol))
                ).scalar_one_or_none()
                if current is None:
                    session.add(
                        EtfRow(
                            symbol=row.symbol,
                            isin=row.isin,
                            name=row.name,
                            amc=row.amc,
                            category=row.category,
                            underlying_index_id=index_id,
                            listing_date=row.listing_date,
                            status=row.status,
                            category_override=row.category_override,
                            created_at=datetime.now(UTC),
                        )
                    )
                else:
                    current.isin = row.isin
                    current.name = row.name
                    current.amc = row.amc
                    current.category = row.category
                    current.underlying_index_id = index_id
                    current.listing_date = row.listing_date
                    current.status = row.status
                    current.category_override = row.category_override
            await session.commit()

    async def upsert_bars(self, rows: list[StoredBar]) -> None:
        if not rows:
            return
        async with self._sf() as session:
            ids = await self._ids(session)
            for row in rows:
                etf_id = ids.get(row.symbol)
                if etf_id is None:
                    continue
                stmt = pg_insert(EtfBarRow).values(
                    etf_id=etf_id,
                    trading_date=row.trading_date,
                    open=row.open,
                    high=row.high,
                    low=row.low,
                    close=row.close,
                    adj_close=row.adj_close,
                    volume=row.volume,
                    traded_value=row.traded_value,
                    source=row.source,
                )
                stmt = stmt.on_conflict_do_update(
                    index_elements=["etf_id", "trading_date"],
                    set_={
                        "open": stmt.excluded.open,
                        "high": stmt.excluded.high,
                        "low": stmt.excluded.low,
                        "close": stmt.excluded.close,
                        "adj_close": stmt.excluded.adj_close,
                        "volume": stmt.excluded.volume,
                        "traded_value": stmt.excluded.traded_value,
                        "source": stmt.excluded.source,
                    },
                )
                await session.execute(stmt)
            await session.commit()

    async def bars_for(self, symbol: str) -> list[StoredBar]:
        bars = await self.all_bars()
        return bars.get(symbol, [])

    async def all_bars(self) -> dict[str, list[StoredBar]]:
        async with self._sf() as session:
            rows = (
                await session.execute(
                    select(EtfBarRow, EtfRow.symbol)
                    .join(EtfRow, EtfRow.id == EtfBarRow.etf_id)
                    .order_by(EtfRow.symbol, EtfBarRow.trading_date)
                )
            ).all()
        grouped: dict[str, list[StoredBar]] = {}
        for bar, symbol in rows:
            grouped.setdefault(symbol, []).append(_bar(symbol, bar))
        return grouped

    async def upsert_nav(self, row: StoredNav) -> None:
        async with self._sf() as session:
            etf_id = (await self._ids(session)).get(row.symbol)
            if etf_id is None:
                return
            stmt = pg_insert(EtfNavRow).values(
                etf_id=etf_id,
                trading_date=row.trading_date,
                ts=_EOD,
                inav=row.inav,
                nav_eod=row.nav_eod,
                source=row.source,
            )
            stmt = stmt.on_conflict_do_update(
                index_elements=["etf_id", "trading_date", "ts"],
                set_={"inav": stmt.excluded.inav, "nav_eod": stmt.excluded.nav_eod, "source": stmt.excluded.source},
            )
            await session.execute(stmt)
            await session.commit()

    async def latest_navs(self) -> dict[str, StoredNav]:
        async with self._sf() as session:
            rows = (
                await session.execute(
                    select(EtfNavRow, EtfRow.symbol)
                    .join(EtfRow, EtfRow.id == EtfNavRow.etf_id)
                    .order_by(EtfRow.symbol, EtfNavRow.trading_date.desc())
                )
            ).all()
        latest: dict[str, StoredNav] = {}
        for nav, symbol in rows:
            if symbol not in latest:
                latest[symbol] = StoredNav(symbol, nav.trading_date, _dec(nav.inav), _dec(nav.nav_eod), nav.source)
        return latest

    async def upsert_fundamental(self, row: StoredFundamental) -> None:
        async with self._sf() as session:
            etf_id = (await self._ids(session)).get(row.symbol)
            if etf_id is None:
                return
            current = (
                await session.execute(
                    select(EtfFundamentalRow)
                    .where(EtfFundamentalRow.etf_id == etf_id)
                    .order_by(EtfFundamentalRow.as_of.desc())
                    .limit(1)
                )
            ).scalar_one_or_none()
            aum = row.aum_inr if row.aum_inr is not None else (current.aum_inr if current else None)
            expense = (
                row.expense_ratio_pct
                if row.expense_ratio_pct is not None
                else (current.expense_ratio_pct if current else None)
            )
            stmt = pg_insert(EtfFundamentalRow).values(
                etf_id=etf_id,
                as_of=row.as_of,
                aum_inr=aum,
                expense_ratio_pct=expense,
                source=row.source,
            )
            stmt = stmt.on_conflict_do_update(
                index_elements=["etf_id", "as_of"],
                set_={
                    "aum_inr": stmt.excluded.aum_inr,
                    "expense_ratio_pct": stmt.excluded.expense_ratio_pct,
                    "source": stmt.excluded.source,
                },
            )
            await session.execute(stmt)
            await session.commit()

    async def latest_fundamentals(self) -> dict[str, StoredFundamental]:
        async with self._sf() as session:
            rows = (
                await session.execute(
                    select(EtfFundamentalRow, EtfRow.symbol)
                    .join(EtfRow, EtfRow.id == EtfFundamentalRow.etf_id)
                    .order_by(EtfRow.symbol, EtfFundamentalRow.as_of.desc())
                )
            ).all()
        latest: dict[str, StoredFundamental] = {}
        for row, symbol in rows:
            if symbol not in latest:
                latest[symbol] = StoredFundamental(
                    symbol, row.as_of, _dec(row.aum_inr), _dec(row.expense_ratio_pct), row.source
                )
        return latest

    async def upsert_index(self, points: list[StoredIndexPoint]) -> None:
        if not points:
            return
        async with self._sf() as session:
            index_id = await self._index_id(session, points[0].name, points[0].source)
            has_tri = any(point.tri_close is not None for point in points)
            index_row = await session.get(IndexRow, index_id)
            if index_row is not None and has_tri:
                index_row.has_tri = True
            for point in points:
                stmt = pg_insert(IndexDailyRow).values(
                    index_id=index_id,
                    trading_date=point.trading_date,
                    close=point.close,
                    tri_close=point.tri_close,
                    source=point.source,
                )
                stmt = stmt.on_conflict_do_update(
                    index_elements=["index_id", "trading_date"],
                    set_={
                        "close": stmt.excluded.close,
                        "tri_close": stmt.excluded.tri_close,
                        "source": stmt.excluded.source,
                    },
                )
                await session.execute(stmt)
            await session.commit()

    async def index_points(self, name: str) -> list[StoredIndexPoint]:
        if not name:
            return []
        async with self._sf() as session:
            rows = (
                await session.execute(
                    select(IndexDailyRow, IndexRow.name)
                    .join(IndexRow, IndexRow.id == IndexDailyRow.index_id)
                    .where(IndexRow.name == name)
                    .order_by(IndexDailyRow.trading_date)
                )
            ).all()
        return [
            StoredIndexPoint(index_name, row.trading_date, _dec(row.close), _dec(row.tri_close), row.source)
            for row, index_name in rows
        ]

    async def save_snapshot(self, symbol: str, as_of, metrics: dict) -> None:
        async with self._sf() as session:
            etf_id = (await self._ids(session)).get(symbol)
            if etf_id is None:
                return
            stmt = pg_insert(EtfSnapshotRow).values(etf_id=etf_id, as_of=as_of, metrics=metrics)
            stmt = stmt.on_conflict_do_update(
                index_elements=["etf_id", "as_of"],
                set_={"metrics": stmt.excluded.metrics},
            )
            await session.execute(stmt)
            await session.commit()

    async def latest_snapshots(self) -> dict[str, tuple]:
        async with self._sf() as session:
            rows = (
                await session.execute(
                    select(EtfSnapshotRow, EtfRow.symbol)
                    .join(EtfRow, EtfRow.id == EtfSnapshotRow.etf_id)
                    .order_by(EtfRow.symbol, EtfSnapshotRow.as_of.desc())
                )
            ).all()
        latest: dict[str, tuple] = {}
        for row, symbol in rows:
            if symbol not in latest:
                latest[symbol] = (row.as_of, row.metrics)
        return latest

    async def add_ingest(self, run: IngestRun) -> IngestRun:
        async with self._sf() as session:
            row = IngestRunRow(
                source=run.source,
                trading_date=run.trading_date,
                status=run.status,
                rows=run.rows,
                error=run.error,
                started_at=run.started_at,
                finished_at=run.finished_at,
            )
            session.add(row)
            await session.commit()
            await session.refresh(row)
            return _run(row)

    async def ingest_runs(self) -> list[IngestRun]:
        async with self._sf() as session:
            rows = (await session.execute(select(IngestRunRow).order_by(IngestRunRow.id.desc()))).scalars().all()
            return [_run(row) for row in rows]

    async def screens(self) -> list[SavedScreen]:
        await self._ensure_presets()
        async with self._sf() as session:
            rows = (await session.execute(select(SavedScreenRow).order_by(SavedScreenRow.id))).scalars().all()
            return [_screen(row) for row in rows]

    async def add_screen(self, screen: SavedScreen) -> SavedScreen:
        async with self._sf() as session:
            row = SavedScreenRow(
                name=screen.name,
                filters=screen.filters,
                sort=screen.sort,
                is_preset=False,
                created_at=screen.created_at,
            )
            session.add(row)
            await session.commit()
            await session.refresh(row)
            return _screen(row)

    async def update_screen(self, screen_id: int, *, name: str, filters: dict, sort: dict | None) -> str:
        async with self._sf() as session:
            row = await session.get(SavedScreenRow, screen_id)
            if row is None:
                return "missing"
            if row.is_preset:
                return "preset"
            row.name = name
            row.filters = filters
            row.sort = sort
            await session.commit()
            return "updated"

    async def delete_screen(self, screen_id: int) -> str:
        async with self._sf() as session:
            row = await session.get(SavedScreenRow, screen_id)
            if row is None:
                return "missing"
            if row.is_preset:
                return "preset"
            await session.delete(row)
            await session.commit()
            return "deleted"

    async def add_basket(self, symbol: str, added_at: datetime) -> None:
        async with self._sf() as session:
            existing = await session.get(BasketDraftRow, symbol)
            if existing is not None:
                return
            session.add(BasketDraftRow(symbol=symbol, target_weight=Decimal(0), added_at=added_at))
            await session.commit()

    async def basket_legs(self) -> list[BasketLeg]:
        async with self._sf() as session:
            rows = (await session.execute(select(BasketDraftRow).order_by(BasketDraftRow.symbol))).scalars().all()
            return [BasketLeg(row.symbol, _dec(row.target_weight) or Decimal(0), row.added_at) for row in rows]

    async def refresh_metrics_view(self) -> None:
        async with self._sf() as session:
            await session.execute(text("REFRESH MATERIALIZED VIEW etf_metrics_latest"))
            await session.commit()

    async def _ensure_presets(self) -> None:
        async with self._sf() as session:
            existing = (
                (await session.execute(select(SavedScreenRow).where(SavedScreenRow.is_preset.is_(True))))
                .scalars()
                .all()
            )
            if existing:
                return
            now = datetime.now(UTC)
            for preset in PRESETS:
                session.add(
                    SavedScreenRow(
                        name=preset["name"],
                        filters=preset["filters"],
                        sort=preset["sort"],
                        is_preset=True,
                        created_at=now,
                    )
                )
            await session.commit()

    async def _ids(self, session) -> dict[str, int]:
        rows = (await session.execute(select(EtfRow.symbol, EtfRow.id))).all()
        return {symbol: etf_id for symbol, etf_id in rows}

    async def _index_id(self, session, name: str, source: str = "niftyindices") -> int | None:
        if not name:
            return None
        row = (await session.execute(select(IndexRow).where(IndexRow.name == name))).scalar_one_or_none()
        if row is None:
            row = IndexRow(name=name, provider=source, has_tri=False)
            session.add(row)
            await session.flush()
        return row.id

    async def _index_names(self, session) -> dict[int, str]:
        rows = (await session.execute(select(IndexRow.id, IndexRow.name))).all()
        return {index_id: name for index_id, name in rows}


def _dec(value: Decimal | None) -> Decimal | None:
    if value is None:
        return None
    return Decimal(value)


def _etf(row: EtfRow, underlying: str) -> StoredEtf:
    return StoredEtf(
        symbol=row.symbol,
        isin=row.isin,
        name=row.name,
        amc=row.amc,
        category=row.category,
        underlying_index=underlying,
        listing_date=row.listing_date,
        status=row.status,
        category_override=row.category_override,
    )


def _bar(symbol: str, row: EtfBarRow) -> StoredBar:
    return StoredBar(
        symbol=symbol,
        trading_date=row.trading_date,
        open=_dec(row.open) or Decimal(0),
        high=_dec(row.high) or Decimal(0),
        low=_dec(row.low) or Decimal(0),
        close=_dec(row.close) or Decimal(0),
        adj_close=_dec(row.adj_close) or Decimal(0),
        volume=int(row.volume),
        traded_value=_dec(row.traded_value) or Decimal(0),
        source=row.source,
    )


def _run(row: IngestRunRow) -> IngestRun:
    return IngestRun(
        row.id, row.source, row.trading_date, row.status, row.rows, row.error, row.started_at, row.finished_at
    )


def _screen(row: SavedScreenRow) -> SavedScreen:
    return SavedScreen(row.id, row.name, row.filters, row.sort, row.is_preset, row.created_at)
