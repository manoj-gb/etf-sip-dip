"""Backtest, sweep, and projection routes."""

from __future__ import annotations

from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from app.api.http import require_user
from app.application.backtest.present import PAST_PERFORMANCE, TAX_LIMITS
from app.application.backtest.project import build_projection
from app.application.backtest.run_backtest import _snapshot_schedule, execute_run
from app.application.backtest.run_sweep import execute_sweep
from app.domain.backtest.rolling import rolling_sip_xirr
from app.domain.money import inr_to_paise

router = APIRouter(tags=["Backtest"])


class EtfLeg(BaseModel):
    symbol: str
    weight: float = 0


class BacktestBody(BaseModel):
    etfs: list[EtfLeg] = Field(min_length=1)
    date_from: date
    date_to: date
    monthly_budget_inr: int = Field(ge=0)
    dip_rules: dict | None = None
    broker_cost_schedule: str | None = None
    decision_price_proxy: str | None = None
    strategies: list[str] | None = None
    seed: int | None = None
    name: str | None = None
    index_proxy_enabled: bool | None = None
    attribution_reference: str | None = None
    smallmid_etfs: list[str] | None = None
    include_ml_gating_model: str | None = None


class SweepBody(BacktestBody):
    grid: dict = Field(default_factory=dict)
    train_fraction: float = 0.7


class ProjectionBody(BaseModel):
    monthly_inr: int = Field(ge=0)
    years: int = Field(ge=1, le=80)
    cagr_scenarios: list[float] = Field(min_length=1)
    step_up_pct_per_year: float = 0
    target_corpus_inr: int | None = None
    plan_id: int | None = None


def _container(request: Request):
    return request.app.state.container


def _disclaimer(row: dict) -> str:
    window = row["data_window"]
    proxy = window.get("decision_price_proxy", "close_of_day")
    fallback = (
        " Close is used until a 15:00 intraday series exists."
        if window.get("intraday_fallback")
        else ""
    )
    return (
        f"{PAST_PERFORMANCE} Decision-price proxy: {proxy}.{fallback} "
        f"Window {window.get('start')} to {window.get('end')}."
    )


def _iso(value) -> str:
    return value.isoformat() if hasattr(value, "isoformat") else str(value)


def _run_view(row: dict, *, full: bool) -> dict:
    view = {
        "id": row["id"],
        "name": row["name"],
        "status": row["status"],
        "progress": float(row["progress"]),
        "error": row["error"],
        "created_at": _iso(row["created_at"]),
        "config_snapshot": row["config_snapshot"],
        "data_window": row["data_window"],
        "disclaimer": _disclaimer(row),
    }
    if full:
        view["results"] = row["results"]
        view["attribution"] = row["attribution"]
    return view


@router.get("/backtests")
async def list_backtests(request: Request, _user: dict = Depends(require_user)) -> list:
    rows = await _container(request).backtest.list_runs()
    return [_run_view(row, full=False) for row in rows]


@router.post("/backtests")
async def start_backtest(body: BacktestBody, request: Request, user: dict = Depends(require_user)):
    if body.date_from > body.date_to:
        raise HTTPException(status_code=422, detail="bad_dates")
    container = _container(request)
    cfg = await container.config.effective()
    schedule_name = body.broker_cost_schedule or cfg.broker.cost_schedule
    try:
        schedule = _snapshot_schedule(schedule_name)
    except KeyError as exc:
        raise HTTPException(status_code=422, detail="unknown_schedule") from exc
    proxy = body.decision_price_proxy or cfg.backtest.decision_price_proxy
    reference = body.attribution_reference or cfg.backtest.attribution_reference
    enabled = cfg.backtest.index_proxy_enabled if body.index_proxy_enabled is None else body.index_proxy_enabled
    snapshot = {
        "etfs": [leg.model_dump() for leg in body.etfs],
        "dates": {"from": body.date_from.isoformat(), "to": body.date_to.isoformat()},
        "budget_inr": body.monthly_budget_inr,
        "dip_overrides": body.dip_rules,
        "cost_schedule_id": schedule_name,
        "cost_schedule": schedule,
        "decision_price_proxy": proxy,
        "fill_model": "paper",
        "seed": cfg.backtest.bootstrap_seed if body.seed is None else body.seed,
        "attribution_reference": reference,
        "index_proxy": {"enabled": enabled, "symbol": reference, "flagged": False},
        "strategies": body.strategies,
        "smallmid_etfs": body.smallmid_etfs or [],
        "include_ml_gating_model": body.include_ml_gating_model,
    }
    run = await container.backtest.create_run(
        name=body.name or " ".join(leg.symbol for leg in body.etfs),
        snapshot=snapshot,
        window={
            "start": None,
            "end": None,
            "truncated": False,
            "data_hash": None,
            "index_proxy": snapshot["index_proxy"],
            "decision_price_proxy": proxy,
        },
        created_at=container.clock.now_utc(),
    )
    version = await container.config.version_id() or None
    await container.audit.write(
        actor=user.get("role", "owner"),
        event_type="backtest.created",
        entity_type="backtest_run",
        entity_id=str(run["id"]),
        payload={"seed": snapshot["seed"], "etfs": [leg.symbol for leg in body.etfs]},
        config_version=version,
    )
    await execute_run(container, run["id"])
    return JSONResponse(status_code=202, content={"id": run["id"]})


@router.get("/backtests/compare")
async def compare_backtests(request: Request, ids: str = Query(), _user: dict = Depends(require_user)) -> dict:
    container = _container(request)
    rows = []
    for raw in ids.split(","):
        row = await container.backtest.get_run(int(raw))
        if row is None:
            raise HTTPException(status_code=404, detail="missing")
        rows.append(_run_view(row, full=True))
    return {"runs": rows, "disclaimer": PAST_PERFORMANCE}


@router.get("/backtests/{run_id}")
async def get_backtest(run_id: int, request: Request, _user: dict = Depends(require_user)) -> dict:
    row = await _container(request).backtest.get_run(run_id)
    if row is None:
        raise HTTPException(status_code=404, detail="missing")
    return _run_view(row, full=True)


@router.get("/backtests/{run_id}/trades")
async def get_trades(
    run_id: int,
    request: Request,
    strategy: str | None = None,
    _user: dict = Depends(require_user),
) -> list:
    row = await _container(request).backtest.get_run(run_id)
    if row is None:
        raise HTTPException(status_code=404, detail="missing")
    trades = row["trades"]
    if strategy:
        trades = [trade for trade in trades if trade["strategy"] == strategy]
    return trades


@router.get("/backtests/{run_id}/attribution")
async def get_attribution(run_id: int, request: Request, _user: dict = Depends(require_user)) -> dict:
    row = await _container(request).backtest.get_run(run_id)
    if row is None:
        raise HTTPException(status_code=404, detail="missing")
    return {"steps": row["attribution"], "disclaimer": PAST_PERFORMANCE}


@router.post("/sweeps")
async def start_sweep(body: SweepBody, request: Request, user: dict = Depends(require_user)):
    if not _valid_split(body.train_fraction):
        raise HTTPException(status_code=422, detail="bad_split")
    container = _container(request)
    cfg = await container.config.effective()
    schedule_name = body.broker_cost_schedule or cfg.broker.cost_schedule
    try:
        schedule = _snapshot_schedule(schedule_name)
    except KeyError as exc:
        raise HTTPException(status_code=422, detail="unknown_schedule") from exc
    reference = body.attribution_reference or cfg.backtest.attribution_reference
    enabled = cfg.backtest.index_proxy_enabled if body.index_proxy_enabled is None else body.index_proxy_enabled
    base = {
        "etfs": [leg.model_dump() for leg in body.etfs],
        "dates": {"from": body.date_from.isoformat(), "to": body.date_to.isoformat()},
        "budget_inr": body.monthly_budget_inr,
        "dip_overrides": body.dip_rules,
        "cost_schedule_id": schedule_name,
        "cost_schedule": schedule,
        "decision_price_proxy": body.decision_price_proxy or cfg.backtest.decision_price_proxy,
        "seed": cfg.backtest.bootstrap_seed if body.seed is None else body.seed,
        "attribution_reference": reference,
        "index_proxy": {"enabled": enabled, "symbol": reference, "flagged": False},
    }
    sweep = await container.backtest.create_sweep(
        base=base,
        grid=body.grid,
        split={"train_fraction": body.train_fraction},
        created_at=container.clock.now_utc(),
    )
    await execute_sweep(container, sweep["id"])
    stored = await container.backtest.get_sweep(sweep["id"])
    return JSONResponse(status_code=202, content={"id": sweep["id"], "warning": _best_warning(stored)})


@router.get("/sweeps/{sweep_id}")
async def get_sweep(sweep_id: int, request: Request, _user: dict = Depends(require_user)) -> dict:
    row = await _container(request).backtest.get_sweep(sweep_id)
    if row is None:
        raise HTTPException(status_code=404, detail="missing")
    best = next((cell for cell in row["cells"] if cell.get("rank_in_sample") == 1), None)
    return {
        "id": row["id"],
        "status": row["status"],
        "split": row["split"],
        "cells": row["cells"],
        "best": best,
        "disclaimer": PAST_PERFORMANCE,
    }


@router.post("/projections")
async def post_projection(body: ProjectionBody, request: Request, user: dict = Depends(require_user)) -> dict:
    container = _container(request)
    cfg = await container.config.effective()
    outputs = build_projection(
        cfg,
        monthly_inr=body.monthly_inr,
        years=body.years,
        scenarios=body.cagr_scenarios,
        step_up_pct=body.step_up_pct_per_year,
        target_inr=body.target_corpus_inr,
    )
    inputs = body.model_dump()
    saved = await container.backtest.save_projection(
        inputs=inputs,
        outputs=outputs,
        plan_id=body.plan_id,
        created_at=container.clock.now_utc(),
    )
    version = await container.config.version_id() or None
    await container.audit.write(
        actor=user.get("role", "owner"),
        event_type="projection.saved",
        entity_type="projection",
        entity_id=str(saved["id"]),
        payload={"monthly_inr": body.monthly_inr, "years": body.years},
        config_version=version,
    )
    return outputs


@router.get("/projections/history-check")
async def history_check(
    request: Request,
    symbols: str = Query(),
    _user: dict = Depends(require_user),
) -> dict:
    container = _container(request)
    cfg = await container.config.effective()
    window = cfg.backtest.rolling_window_years
    monthly = inr_to_paise(cfg.sip.monthly_budget_inr)
    series = []
    truncated = False
    for symbol in [part for part in symbols.split(",") if part]:
        rows = await container.universe.bars_for(symbol)
        closes = [(row.trading_date, inr_to_paise(row.close)) for row in rows]
        spread = rolling_sip_xirr(closes, window_years=window, monthly_paise=monthly)
        if spread is None:
            truncated = True
            series.append({"symbol": symbol, "min": None, "median": None, "max": None})
        else:
            low, mid, high = spread
            series.append({"symbol": symbol, "min": float(low), "median": float(mid), "max": float(high)})
    return {
        "window_years": window,
        "truncated": truncated,
        "series": series,
        "disclaimer": f"{PAST_PERFORMANCE} {TAX_LIMITS}",
    }


def _valid_split(value: float) -> bool:
    return 0 < value < 1


def _best_warning(stored: dict | None) -> bool:
    if not stored:
        return False
    best = next((cell for cell in stored["cells"] if cell.get("rank_in_sample") == 1), None)
    return bool(best and best.get("warning"))
