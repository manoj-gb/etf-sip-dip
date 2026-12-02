"""ETF screener HTTP routes. Shapes follow specs/002-etf-universe-screener/contracts/openapi.yaml."""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import JSONResponse, PlainTextResponse, Response
from pydantic import BaseModel, Field

from app.api.http import require_owner, require_user
from app.application.etf.jobs import run_eod, run_metrics
from app.application.etf.query import (
    TooManySymbols,
    UnknownSymbol,
    bars_payload,
    basket_payload,
    compare_rows,
    csv_for,
    detail_row,
    query_from_body,
    row_payload,
    run_screen,
    screens_payload,
    tracking_payload,
)
from app.domain.etf.registry import METRICS
from app.domain.etf.screener import InvalidQuery, UnknownMetric, screen
from app.domain.etf.stored import SavedScreen

router = APIRouter()


class ScreenBody(BaseModel):
    categories: list[str] = Field(
        default_factory=list,
        description="NSE ETF Underlying values: EQUITY, DEBT, COMMODITY, GLOBAL INDICES.",
    )
    filters: list[dict] = Field(
        default_factory=list,
        description="Each item is {metric, min, max}. metric is a key from GET /etfs/metrics.",
    )
    search: str | None = Field(
        default=None,
        description="Matches symbol, name, category, and the NSE underlying index name.",
    )
    include_inactive: bool = Field(default=False, description="Include delisted and suspended ETFs.")
    sort: dict | None = Field(default=None, description="{metric, dir}. dir is asc or desc.")
    page: int = Field(default=1, description="Page number, starting at 1.")
    page_size: int = Field(default=50, description="Rows per page. Maximum 250.")


class SaveScreenBody(BaseModel):
    name: str = Field(description="Name shown in the screen list.")
    filters: dict = Field(description="The same fields you POST to /etfs: categories, filters, search.")
    sort: dict | None = Field(default=None, description="{metric, dir}. dir is asc or desc.")


def _container(request: Request):
    return request.app.state.container


def _floor(cfg) -> Decimal:
    return Decimal(cfg.screener.liquidity_floor_inr)


async def _context(container):
    cfg = await container.config.effective()
    etfs = await container.universe.list_etfs()
    snapshots = await container.universe.latest_snapshots()
    runs = await container.universe.ingest_runs()
    return cfg, etfs, snapshots, runs


@router.get("/etfs/metrics", tags=["ETF screener"], summary="List screener metrics")
async def metric_registry(_user: dict = Depends(require_user)) -> dict:
    """Every metric you can filter or sort: key, label, unit, and what a higher value means."""
    return {
        "metrics": [
            {
                "key": item.key,
                "label": item.label,
                "unit": item.unit,
                "type": item.type,
                "filterable": item.filterable,
                "sortable": item.sortable,
                "direction_good": item.direction_good,
                "description": item.description,
            }
            for item in METRICS
        ]
    }


@router.get("/etfs/compare", tags=["ETF screener"], summary="Compare ETFs side by side")
async def compare_etfs(
    request: Request,
    symbols: str = Query(..., description="Comma-separated symbols. At most compare_limit, default 4."),
    _user: dict = Depends(require_user),
) -> dict:
    """The same metric row as the screener, for the symbols you name."""
    container = _container(request)
    cfg, etfs, snapshots, _runs = await _context(container)
    chosen = [symbol.strip() for symbol in symbols.split(",") if symbol.strip()]
    try:
        rows = compare_rows(
            etfs, snapshots, chosen, limit=cfg.screener.compare_limit, liquidity_floor=_floor(cfg)
        )
    except TooManySymbols as exc:
        raise HTTPException(status_code=422, detail="compare_limit") from exc
    except UnknownSymbol as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return {"items": [row_payload(row) for row in rows]}


@router.get("/etfs/ingest-runs", tags=["ETF screener"], summary="List universe load runs")
async def list_ingest_runs(request: Request, _user: dict = Depends(require_user)) -> dict:
    """Whether each file load and metric refresh succeeded, failed, or was skipped."""
    runs = await _container(request).universe.ingest_runs()
    return {
        "items": [
            {
                "id": run.id,
                "source": run.source,
                "date": run.trading_date.isoformat(),
                "status": run.status,
                "rows": run.rows,
                "error": run.error,
                "started_at": run.started_at.isoformat(),
                "finished_at": None if run.finished_at is None else run.finished_at.isoformat(),
            }
            for run in runs
        ]
    }


@router.post("/etfs/export.csv", tags=["ETF screener"], summary="Download a screen as CSV")
async def export_csv(body: ScreenBody, request: Request, _user: dict = Depends(require_owner)) -> Response:
    """Owner only. Same filters as POST /etfs. The file contains the page named in the body."""
    container = _container(request)
    cfg, etfs, snapshots, _runs = await _context(container)
    try:
        page = screen(_rows(etfs, snapshots, cfg), query_from_body(body.model_dump()))
    except (UnknownMetric, InvalidQuery) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return PlainTextResponse(csv_for(page), media_type="text/csv")


def _rows(etfs, snapshots, cfg):
    from app.application.etf.query import rows_from_store

    return rows_from_store(etfs, snapshots, liquidity_floor=_floor(cfg))


@router.post("/etfs/refresh", tags=["ETF screener"], summary="Reload files and recompute metrics")
async def refresh_universe(request: Request, _user: dict = Depends(require_owner)) -> Response:
    """Owner only. Reads screener.data_dir, then recomputes metrics. Always returns 202."""
    container = _container(request)
    cfg = await container.config.effective()
    failed = False
    try:
        await run_eod(
            container.universe,
            clock=container.clock,
            cfg=cfg,
            notifier=container.notifier,
            config_dir=container.settings.config_dir,
        )
    except Exception:
        failed = True
    try:
        await run_metrics(container.universe, clock=container.clock, cfg=cfg)
    except Exception:
        failed = True
    return JSONResponse({"status": "failed" if failed else "accepted"}, status_code=202)


@router.post("/etfs", tags=["ETF screener"], summary="Screen the ETF universe")
async def screen_etfs(body: ScreenBody, request: Request, _user: dict = Depends(require_user)) -> dict:
    """Filter, sort, and page ETFs. category is the NSE asset class. Search matches the index name."""
    container = _container(request)
    cfg, etfs, snapshots, runs = await _context(container)
    try:
        return run_screen(
            etfs,
            snapshots,
            body.model_dump(),
            liquidity_floor=_floor(cfg),
            runs=runs,
            now=container.clock.now_utc(),
            stale_after_hours=cfg.screener.stale_after_hours,
        )
    except (UnknownMetric, InvalidQuery) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.get("/etfs/{symbol}/bars", tags=["ETF screener"], summary="Price history for one ETF")
async def etf_bars(
    symbol: str,
    request: Request,
    start: date | None = Query(None, alias="from", description="First date to include."),
    end: date | None = Query(None, alias="to", description="Last date to include."),
    interval: str = Query("1d", description="1d, 1w, or 1m."),
    _user: dict = Depends(require_user),
) -> dict:
    """Daily bars from the NSE bhavcopy. Week and month bars collapse those days."""
    if interval not in {"1d", "1w", "1m"}:
        raise HTTPException(status_code=422, detail="interval")
    container = _container(request)
    etfs = await container.universe.list_etfs()
    if not any(etf.symbol == symbol for etf in etfs):
        raise HTTPException(status_code=404, detail=symbol)
    bars = await container.universe.bars_for(symbol)
    return {"items": bars_payload(bars, start=start, end=end, interval=interval)}


@router.get("/etfs/{symbol}/tracking", tags=["ETF screener"], summary="Tracking versus the ETF's index")
async def etf_tracking(symbol: str, request: Request, _user: dict = Depends(require_user)) -> dict:
    """Cumulative return gap between the ETF and the NSE underlying index named on it."""
    container = _container(request)
    etfs = await container.universe.list_etfs()
    etf = next((row for row in etfs if row.symbol == symbol), None)
    if etf is None:
        raise HTTPException(status_code=404, detail=symbol)
    bars = await container.universe.bars_for(symbol)
    points = await container.universe.index_points(etf.underlying_index)
    return {"items": tracking_payload(bars, points)}


@router.post("/etfs/{symbol}/basket", tags=["ETF screener"], summary="Add an ETF to the SIP basket draft")
async def add_basket(symbol: str, request: Request, _user: dict = Depends(require_owner)) -> dict:
    """Owner only. Stores the symbol with weight 0. The SIP plan that buys it is not built yet."""
    container = _container(request)
    etfs = await container.universe.list_etfs()
    if not any(etf.symbol == symbol for etf in etfs):
        raise HTTPException(status_code=404, detail=symbol)
    await container.universe.add_basket(symbol, container.clock.now_utc())
    return {"items": basket_payload(await container.universe.basket_legs())}


@router.get("/etfs/{symbol}", tags=["ETF screener"], summary="One ETF and its metrics")
async def etf_detail(symbol: str, request: Request, _user: dict = Depends(require_user)) -> dict:
    """Identity, NSE category, underlying index, and the latest metric snapshot with source and as-of."""
    container = _container(request)
    cfg, etfs, snapshots, _runs = await _context(container)
    try:
        return row_payload(detail_row(etfs, snapshots, symbol, liquidity_floor=_floor(cfg)))
    except UnknownSymbol as exc:
        raise HTTPException(status_code=404, detail=symbol) from exc


@router.get("/screens", tags=["Saved screens"], summary="List saved and preset screens")
async def list_screens(request: Request, _user: dict = Depends(require_user)) -> dict:
    """Presets are Low-cost index, Liquid smallcap, and Low tracking error. They cannot be deleted."""
    return {"items": screens_payload(await _container(request).universe.screens())}


@router.post("/screens", tags=["Saved screens"], summary="Save a screen")
async def save_screen(body: SaveScreenBody, request: Request, _user: dict = Depends(require_owner)) -> Response:
    """Owner only. Stores a name and the filter body so you can run it again."""
    container = _container(request)
    stored = await container.universe.add_screen(
        SavedScreen(
            id=0,
            name=body.name,
            filters=body.filters,
            sort=body.sort,
            is_preset=False,
            created_at=container.clock.now_utc(),
        )
    )
    return JSONResponse(screens_payload([stored])[0], status_code=201)


@router.put("/screens/{screen_id}", tags=["Saved screens"], summary="Rename or update a screen")
async def update_screen(
    screen_id: int, body: SaveScreenBody, request: Request, _user: dict = Depends(require_owner)
) -> dict:
    """Owner only. Presets return 403."""
    result = await _container(request).universe.update_screen(
        screen_id, name=body.name, filters=body.filters, sort=body.sort
    )
    if result == "preset":
        raise HTTPException(status_code=403, detail="preset")
    if result == "missing":
        raise HTTPException(status_code=404, detail="screen")
    screens = await _container(request).universe.screens()
    found = next(screen for screen in screens if screen.id == screen_id)
    return screens_payload([found])[0]


@router.delete("/screens/{screen_id}", tags=["Saved screens"], summary="Delete a saved screen")
async def delete_screen(screen_id: int, request: Request, _user: dict = Depends(require_owner)) -> Response:
    """Owner only. Presets return 403. A missing id returns 404."""
    result = await _container(request).universe.delete_screen(screen_id)
    if result == "preset":
        raise HTTPException(status_code=403, detail="preset")
    if result == "missing":
        raise HTTPException(status_code=404, detail="screen")
    return Response(status_code=204)
