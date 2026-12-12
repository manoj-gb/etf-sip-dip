"""Model lab routes. Shapes follow specs/004-ml-model-lab/contracts/openapi.yaml."""

from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from app.adapters.ml.jev import usage_view
from app.api.http import require_user
from app.application.ml.explain import explain_prediction
from app.application.ml.promotion import PromotionDenied, evidence_for, set_mode
from app.application.ml.runs import RunError, start_run

router = APIRouter(tags=["Model lab"])


class RunBody(BaseModel):
    models: list[str] = Field(default_factory=list)
    kind: str = "walk_forward"
    seed: int | None = None


class ModeBody(BaseModel):
    mode: Literal["off", "shadow", "gating"]
    reason: str = ""


def _container(request: Request):
    return request.app.state.container


@router.get("/ml/models/{key}/eligibility")
async def eligibility(key: str, request: Request, _user=Depends(require_user)):
    try:
        return await evidence_for(_container(request), key)
    except KeyError:
        raise HTTPException(status_code=404, detail="unknown model") from None


@router.put("/ml/models/{key}/mode")
async def put_mode(key: str, body: ModeBody, request: Request, principal=Depends(require_user)):
    container = _container(request)
    try:
        return await set_mode(container, key, body.mode, reason=body.reason, actor=principal.get("role", "owner"))
    except KeyError:
        raise HTTPException(status_code=404, detail="unknown model") from None
    except PromotionDenied as exc:
        return JSONResponse(status_code=412, content=exc.evidence)


@router.get("/ml/leaderboard")
async def leaderboard(request: Request, scope: str = Query(default="walk_forward"), _user=Depends(require_user)):
    return _container(request).ml.leaderboard(scope)


@router.get("/ml/models/{key}/metrics")
async def model_metrics(
    key: str,
    request: Request,
    scope: str = Query(default="walk_forward"),
    _user=Depends(require_user),
):
    row = _container(request).ml.metrics_for(key, scope)
    if row is None:
        raise HTTPException(status_code=404, detail="no metrics for this model")
    return row


@router.get("/ml/models/{key}/metrics/history")
async def metric_history(
    key: str,
    request: Request,
    metric: str = Query(default="f1"),
    scope: str = Query(default="live_30d"),
    _user=Depends(require_user),
):
    allowed = {"accuracy", "precision", "recall", "f1", "roc_auc", "brier"}
    if metric not in allowed:
        raise HTTPException(status_code=422, detail="unknown metric")
    rows = _container(request).ml.metric_history(key, scope)
    return [
        {"computed_on": row["computed_on"], "value": row.get(metric), "n": row["n"]}
        for row in rows
        if row.get("computed_on")
    ]


@router.get("/ml/jev/usage")
async def jev_usage(request: Request, _user=Depends(require_user)):
    container = _container(request)
    cfg = await container.config.effective()
    return usage_view(container.ml, cfg, container.clock.today_ist().isoformat())


@router.get("/ml/predictions")
async def list_predictions(
    request: Request,
    model: str | None = None,
    etf: str | None = None,
    resolved: bool | None = None,
    _user=Depends(require_user),
):
    return _container(request).ml.list_predictions(model=model, symbol=etf, resolved=resolved)


@router.get("/ml/predictions/{prediction_id}/explain")
async def explain(prediction_id: int, request: Request, _user=Depends(require_user)):
    try:
        return await explain_prediction(_container(request), prediction_id)
    except KeyError:
        raise HTTPException(status_code=404, detail="prediction not found") from None


@router.get("/ml/drift")
async def drift(request: Request, _user=Depends(require_user)):
    row = _container(request).ml.latest_drift()
    return row or {"computed_on": None, "flags": []}


@router.get("/ml/runs")
async def list_runs(request: Request, _user=Depends(require_user)):
    return _container(request).ml.runs


@router.get("/ml/runs/{run_id}")
async def get_run(run_id: int, request: Request, _user=Depends(require_user)):
    row = _container(request).ml.get_run(run_id)
    if row is None:
        raise HTTPException(status_code=404, detail="run not found")
    return row


@router.post("/ml/runs")
async def post_run(body: RunBody, request: Request, _user=Depends(require_user)):
    container = _container(request)
    cfg = await container.config.effective()
    try:
        runs = await start_run(
            container.universe,
            container.ml,
            cfg,
            models=body.models,
            kind=body.kind,
            seed=body.seed,
            config_dir=container.settings.config_dir,
        )
    except RunError as exc:
        status = 409 if exc.code == "empty" else 422
        raise HTTPException(status_code=status, detail=exc.message) from exc
    return JSONResponse(status_code=202, content={"runs": runs})
