"""Screener, detail, compare, screens, and the SIP basket draft."""

from __future__ import annotations

import csv
import io
from datetime import date, datetime, timedelta
from decimal import Decimal

from app.domain.etf.bars import aggregate_bars
from app.domain.etf.registry import METRICS
from app.domain.etf.screener import MetricFilter, ScreenQuery, ScreenRow, screen
from app.domain.etf.stored import BasketLeg, SavedScreen, StoredBar


class UnknownSymbol(KeyError):
    pass


class TooManySymbols(ValueError):
    def __init__(self, limit: int) -> None:
        self.limit = limit
        super().__init__(limit)


def rows_from_store(etfs: list, snapshots: dict, *, liquidity_floor: Decimal) -> list[ScreenRow]:
    rows: list[ScreenRow] = []
    for etf in etfs:
        _as_of, metrics = snapshots.get(etf.symbol, (None, {}))
        traded = _decimal(metrics.get("avg_traded_value_3m"))
        warning = traded is not None and traded < liquidity_floor
        rows.append(
            ScreenRow(
                symbol=etf.symbol,
                name=etf.name,
                category=etf.category,
                status=etf.status,
                isin=etf.isin,
                amc=etf.amc,
                underlying_index=etf.underlying_index,
                metrics=metrics,
                liquidity_warning=warning,
            )
        )
    return rows


def stale_state(runs: list, now: datetime, stale_after_hours: int) -> tuple[bool, datetime | None]:
    considered = [run for run in runs if run.source in {"eod_data", "metrics_refresh"}]
    successes = [run.finished_at for run in considered if run.status == "succeeded" and run.finished_at]
    last = max(successes) if successes else None
    latest = max(considered, key=lambda run: run.started_at) if considered else None
    if latest is not None and latest.status == "failed":
        return True, last
    if last is None:
        return True, None
    return now - last > timedelta(hours=stale_after_hours), last


def query_from_body(body: dict) -> ScreenQuery:
    sort = body.get("sort") or {}
    filters = tuple(
        MetricFilter(
            item["metric"],
            _bound(item.get("min")),
            _bound(item.get("max")),
        )
        for item in body.get("filters") or []
    )
    return ScreenQuery(
        categories=tuple(body.get("categories") or []),
        filters=filters,
        search=body.get("search") or "",
        include_inactive=bool(body.get("include_inactive")),
        sort_metric=sort.get("metric"),
        sort_dir=sort.get("dir") or "desc",
        page=int(body.get("page") or 1),
        page_size=int(body.get("page_size") or 50),
    )


def screen_payload(page, *, stale: bool, last_refresh: datetime | None) -> dict:
    return {
        "total": page.total,
        "stale": stale,
        "last_refresh": None if last_refresh is None else last_refresh.isoformat(),
        "items": [row_payload(row) for row in page.items],
    }


def row_payload(row: ScreenRow) -> dict:
    return {
        "symbol": row.symbol,
        "name": row.name,
        "category": row.category,
        "status": row.status,
        "isin": row.isin,
        "amc": row.amc,
        "underlying_index": row.underlying_index,
        "liquidity_warning": row.liquidity_warning,
        "metrics": row.metrics,
    }


def run_screen(etfs, snapshots, body: dict, *, liquidity_floor: Decimal, runs, now, stale_after_hours: int) -> dict:
    page = screen(rows_from_store(etfs, snapshots, liquidity_floor=liquidity_floor), query_from_body(body))
    stale, last = stale_state(runs, now, stale_after_hours)
    return screen_payload(page, stale=stale, last_refresh=last)


def detail_row(etfs, snapshots, symbol: str, *, liquidity_floor: Decimal) -> ScreenRow:
    rows = rows_from_store(etfs, snapshots, liquidity_floor=liquidity_floor)
    found = next((row for row in rows if row.symbol == symbol), None)
    if found is None:
        raise UnknownSymbol(symbol)
    return found


def compare_rows(etfs, snapshots, symbols: list[str], *, limit: int, liquidity_floor: Decimal) -> list[ScreenRow]:
    if len(symbols) > limit:
        raise TooManySymbols(limit)
    rows = []
    for symbol in symbols:
        rows.append(detail_row(etfs, snapshots, symbol, liquidity_floor=liquidity_floor))
    return rows


def bars_payload(bars: list[StoredBar], *, start: date | None, end: date | None, interval: str) -> list[dict]:
    chosen = [
        bar
        for bar in bars
        if (start is None or bar.trading_date >= start) and (end is None or bar.trading_date <= end)
    ]
    return [
        {
            "date": bar.trading_date.isoformat(),
            "open": format(bar.open, "f"),
            "high": format(bar.high, "f"),
            "low": format(bar.low, "f"),
            "close": format(bar.close, "f"),
            "volume": bar.volume,
            "traded_value": format(bar.traded_value, "f"),
        }
        for bar in aggregate_bars(chosen, interval)
    ]


def tracking_payload(bars: list[StoredBar], index_points: list) -> list[dict]:
    tri = {point.trading_date: point.tri_close for point in index_points if point.tri_close is not None}
    ordered = sorted(bars, key=lambda bar: bar.trading_date)
    joined = [(bar, tri[bar.trading_date]) for bar in ordered if bar.trading_date in tri]
    if len(joined) < 2:
        return []
    base_etf = joined[0][0].adj_close
    base_index = joined[0][1]
    payload = []
    for bar, index_value in joined:
        etf_return = bar.adj_close / base_etf - 1
        index_return = index_value / base_index - 1
        payload.append(
            {
                "date": bar.trading_date.isoformat(),
                "etf_close": format(bar.adj_close, "f"),
                "tri_close": format(index_value, "f"),
                "tracking_diff_pct": format((etf_return - index_return) * 100, "f"),
            }
        )
    return payload


def screens_payload(screens: list[SavedScreen]) -> list[dict]:
    return [
        {
            "id": screen.id,
            "name": screen.name,
            "filters": screen.filters,
            "sort": screen.sort,
            "is_preset": screen.is_preset,
        }
        for screen in screens
    ]


def csv_for(page) -> str:
    buffer = io.StringIO()
    keys = [item.key for item in METRICS]
    writer = csv.writer(buffer)
    writer.writerow(["symbol", "name", "category", *keys])
    for row in page.items:
        writer.writerow(
            [
                row.symbol,
                row.name,
                row.category,
                *[_cell(row.metrics.get(key)) for key in keys],
            ]
        )
    return buffer.getvalue()


def basket_payload(legs: list[BasketLeg]) -> list[dict]:
    return [
        {"symbol": leg.symbol, "target_weight": format(leg.target_weight, "f")}
        for leg in legs
    ]


def _bound(value: object) -> Decimal | None:
    if value is None:
        return None
    return Decimal(str(value))


def _decimal(payload: dict | None) -> Decimal | None:
    if not payload or payload.get("value") is None:
        return None
    return Decimal(str(payload["value"]))


def _cell(payload: dict | None) -> str:
    if not payload or payload.get("value") is None:
        return ""
    return str(payload["value"])
