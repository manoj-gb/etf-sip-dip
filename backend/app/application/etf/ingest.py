"""Apply a parsed universe batch. A failure before this function leaves stored rows untouched."""

from __future__ import annotations

from dataclasses import dataclass, replace

from app.domain.etf.models import DailyBar, EtfListing, ExpenseRecord, FundamentalRecord, IndexPoint, NavRecord
from app.domain.etf.stored import StoredBar, StoredEtf, StoredFundamental, StoredIndexPoint, StoredNav


@dataclass
class IngestBatch:
    listings: list[EtfListing]
    bars: list[DailyBar]
    navs: list[NavRecord]
    expenses: list[ExpenseRecord]
    fundamentals: list[FundamentalRecord]
    index_points: list[IndexPoint]


class SourceNotConfigured(Exception):
    pass


async def apply_batch(repo: object, batch: IngestBatch) -> int:
    existing = {row.symbol: row for row in await repo.list_etfs()}
    incoming: dict[str, StoredEtf] = {}
    for listing in batch.listings:
        previous = existing.get(listing.symbol)
        override = bool(previous and previous.category_override)
        category = previous.category if override and previous else listing.asset_class
        incoming[listing.symbol] = StoredEtf(
            symbol=listing.symbol,
            isin=listing.isin,
            name=listing.name or (previous.name if previous else listing.symbol),
            amc=previous.amc if previous else "",
            category=category,
            underlying_index=listing.underlying_index,
            listing_date=listing.listing_date,
            status="active",
            category_override=override,
        )
    if incoming:
        for symbol, previous in existing.items():
            if symbol not in incoming and previous.status == "active":
                incoming[symbol] = replace(previous, status="delisted")
        await repo.upsert_etfs(list(incoming.values()))
    etfs = await repo.list_etfs()
    symbols = {row.symbol for row in etfs}
    by_isin = {row.isin: row for row in etfs if row.isin}
    by_name = {row.name.casefold(): row for row in etfs}
    bars = [
        StoredBar(
            symbol=bar.symbol,
            trading_date=bar.trading_date,
            open=bar.open,
            high=bar.high,
            low=bar.low,
            close=bar.close,
            adj_close=bar.close,
            volume=bar.volume,
            traded_value=bar.traded_value,
            source=bar.source,
        )
        for bar in batch.bars
        if bar.symbol in symbols
    ]
    await repo.upsert_bars(bars)
    for nav in batch.navs:
        etf = by_isin.get(nav.isin or "")
        if etf is None:
            continue
        if nav.amc and not etf.amc:
            etf = replace(etf, amc=nav.amc)
            await repo.upsert_etfs([etf])
            by_isin[etf.isin] = etf
        await repo.upsert_nav(
            StoredNav(etf.symbol, nav.as_of, nav.nav, nav.nav, nav.source)
        )
    for expense in batch.expenses:
        etf = by_name.get(expense.scheme_name.casefold())
        if etf is None:
            continue
        ratio = expense.direct_ter_pct if expense.direct_ter_pct is not None else expense.regular_ter_pct
        await repo.upsert_fundamental(
            StoredFundamental(etf.symbol, expense.as_of, None, ratio, expense.source)
        )
    for row in batch.fundamentals:
        if row.symbol not in symbols:
            continue
        await repo.upsert_fundamental(
            StoredFundamental(row.symbol, row.as_of, row.aum_inr, row.expense_ratio_pct, row.source)
        )
    grouped: dict[str, list[StoredIndexPoint]] = {}
    for point in batch.index_points:
        grouped.setdefault(point.name, []).append(
            StoredIndexPoint(point.name, point.trading_date, point.close, point.tri_close, point.source)
        )
    for points in grouped.values():
        await repo.upsert_index(points)
    return len(incoming) + len(bars) + len(batch.navs) + len(batch.index_points)
