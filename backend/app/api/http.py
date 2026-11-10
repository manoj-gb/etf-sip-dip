"""Foundation HTTP routes. Shapes follow specs/001-foundation/contracts/openapi.yaml."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from fastapi.responses import JSONResponse, PlainTextResponse
from pydantic import BaseModel

from app.application.config_alerts import format_config_change_message
from app.application.run_job import DatabaseUnavailable, run_job
from app.application.schedule import next_daily_run, next_retrain, scheduled_time, trigger_specs
from app.config.validators import ConfigRejected, checklist_green, checklist_view
from app.core.logging import bind_correlation, clear_correlation
from app.domain.records import ConfigVersion

router = APIRouter()
COOKIE = "insider_session"


class LoginBody(BaseModel):
    password: str
    totp: str | None = None


class ConfigBody(BaseModel):
    changes: dict
    reason: str | None = None


class KillBody(BaseModel):
    enabled: bool


class ModeBody(BaseModel):
    mode: str
    confirmation: str | None = None


def _container(request: Request):
    return request.app.state.container


def _version(row: ConfigVersion) -> dict:
    return {
        "id": row.id,
        "created_at": row.created_at.isoformat(),
        "actor": row.actor,
        "diff": row.diff,
        "reason": row.reason,
        "rolled_back_from": row.rolled_back_from,
    }


async def require_user(request: Request) -> dict:
    from app.application.auth import AuthFailed

    container = _container(request)
    api_key = request.headers.get("x-api-key")
    if container.settings.api_key and api_key == container.settings.api_key:
        principal = {"role": "owner", "api_key": True}
        request.state.principal = principal
        return principal
    token = request.cookies.get(COOKIE)
    if not token:
        raise HTTPException(status_code=401, detail="login required")
    try:
        principal = await container.auth.principal(token)
    except AuthFailed as exc:
        raise HTTPException(status_code=401, detail=exc.code) from exc
    request.state.principal = principal
    return principal


async def require_owner(principal: dict = Depends(require_user)) -> dict:
    if principal.get("role") != "owner":
        raise HTTPException(status_code=403, detail="owner required")
    return principal


def _rejected(exc: ConfigRejected) -> JSONResponse:
    return JSONResponse(status_code=422, content={"errors": exc.errors})


async def _audit_config(container, principal: dict, version: ConfigVersion) -> None:
    if version.id == 0:
        return
    await container.audit.write(
        actor=principal.get("role", "owner"),
        event_type="config.changed",
        entity_type="config",
        entity_id=str(version.id),
        payload={"diff": version.diff, "reason": version.reason},
        config_version=version.id,
    )
    await container.notifier.send("config_change", format_config_change_message(version))


@router.post("/auth/login")
async def login(body: LoginBody, request: Request, response: Response) -> dict:
    from app.application.auth import AuthFailed

    container = _container(request)
    ip = request.client.host if request.client else "unknown"
    try:
        role, token = await container.auth.login(body.password, body.totp, ip)
    except AuthFailed as exc:
        status = 429 if exc.code in {"locked", "rate_limited"} else 401
        raise HTTPException(status_code=status, detail=exc.code) from exc
    cfg = await container.config.effective()
    response.set_cookie(
        COOKIE,
        token,
        httponly=True,
        samesite="strict",
        secure=cfg.auth.cookie_secure,
        max_age=cfg.auth.session_absolute_hours * 3600,
        path="/",
    )
    return {"role": role}


@router.get("/config")
async def get_config(request: Request, _user: dict = Depends(require_user)) -> dict:
    cfg = await _container(request).config.effective()
    return cfg.model_dump(mode="json")


@router.put("/config")
async def put_config(
    body: ConfigBody,
    request: Request,
    dry_run: bool = False,
    principal: dict = Depends(require_owner),
) -> Response:
    container = _container(request)
    try:
        version = await container.config.save(
            body.changes, actor=principal["role"], reason=body.reason, dry_run=dry_run
        )
    except ConfigRejected as exc:
        return _rejected(exc)
    await _audit_config(container, principal, version)
    status = 200
    return JSONResponse(_version(version), status_code=status)


@router.get("/config/versions")
async def config_versions(request: Request, _user: dict = Depends(require_user)) -> list:
    rows = await _container(request).config.history()
    return [_version(row) for row in rows]


@router.post("/config/versions/{version_id}/rollback")
async def rollback(version_id: int, request: Request, principal: dict = Depends(require_owner)) -> Response:
    container = _container(request)
    try:
        version = await container.config.rollback(version_id, actor=principal["role"])
    except KeyError:
        raise HTTPException(status_code=404, detail="version not found") from None
    except ConfigRejected as exc:
        return _rejected(exc)
    await _audit_config(container, principal, version)
    return JSONResponse(_version(version), status_code=201)


@router.get("/config/export")
async def export_config(request: Request, _user: dict = Depends(require_user)) -> PlainTextResponse:
    text = await _container(request).config.export_yaml()
    return PlainTextResponse(text, media_type="application/yaml")


@router.post("/config/import")
async def import_config(request: Request, principal: dict = Depends(require_owner)) -> Response:
    container = _container(request)
    raw = (await request.body()).decode()
    try:
        version = await container.config.import_yaml(raw, actor=principal["role"])
    except ConfigRejected as exc:
        return _rejected(exc)
    await _audit_config(container, principal, version)
    return JSONResponse(_version(version))


@router.get("/audit")
async def query_audit(
    request: Request,
    start: datetime | None = Query(default=None, alias="from"),
    end: datetime | None = Query(default=None, alias="to"),
    event_type: str | None = None,
    entity_id: str | None = None,
    correlation_id: str | None = None,
    cursor: int | None = None,
    limit: int = Query(default=100, le=500),
    _user: dict = Depends(require_user),
) -> dict:
    items, next_cursor = await _container(request).audit.query(
        start=start,
        end=end,
        event_type=event_type,
        entity_id=entity_id,
        correlation_id=correlation_id,
        cursor=cursor,
        limit=limit,
    )
    return {
        "items": [
            {
                "id": item.id,
                "ts": item.ts.isoformat(),
                "actor": item.actor,
                "event_type": item.event_type,
                "entity_type": item.entity_type,
                "entity_id": item.entity_id,
                "correlation_id": str(item.correlation_id),
                "config_version": item.config_version,
                "payload": item.payload,
            }
            for item in items
        ],
        "next_cursor": next_cursor,
    }


def _next_run(name: str, cfg, now, calendar) -> datetime:
    if name == "retrain":
        return next_retrain(now, cfg)
    scheduled = scheduled_time(name, cfg)
    assert scheduled is not None
    candidate = next_daily_run(now, scheduled, cfg)
    if name not in cfg.schedule.calendar_jobs:
        return candidate
    zone = ZoneInfo(cfg.market.timezone)
    for _ in range(21):
        if calendar.is_trading_day(candidate.astimezone(zone).date()):
            return candidate
        candidate = candidate + timedelta(days=1)
    return candidate


@router.get("/jobs")
async def list_jobs(request: Request, _user: dict = Depends(require_user)) -> list:
    container = _container(request)
    cfg = await container.config.effective()
    calendar = await container.calendar.snapshot()
    now = container.clock.now_ist()
    items = []
    for spec in trigger_specs(cfg):
        name = str(spec["id"])
        last = await container.jobs.last_for(name)
        nxt = _next_run(name, cfg, now, calendar)
        if name == "retrain":
            schedule = cfg.schedule.retrain
        else:
            scheduled = scheduled_time(name, cfg)
            schedule = scheduled.strftime("%H:%M") if scheduled else ""
        items.append(
            {
                "name": name,
                "schedule": schedule,
                "next_run": nxt.astimezone(UTC).isoformat(),
                "last_status": last.status if last else None,
                "last_run": last.started_at.isoformat() if last else None,
            }
        )
    return items


@router.post("/jobs/{name}/run")
async def run_named_job(name: str, request: Request, _user: dict = Depends(require_owner)) -> Response:
    container = _container(request)
    cfg = await container.config.effective()
    if cfg.risk.mode == "live" and not checklist_green(cfg):
        raise HTTPException(status_code=403, detail="live checklist is not green")
    known = {str(spec["id"]) for spec in trigger_specs(cfg)}
    if name not in known:
        raise HTTPException(status_code=404, detail="unknown job")
    calendar = await container.calendar.snapshot()

    async def handler(_ctx: object) -> None:
        return None

    try:
        result = await run_job(
            name,
            clock=container.clock,
            config_service=container.config,
            calendar=calendar,
            jobs=container.jobs,
            audit=container.audit,
            notifier=container.notifier,
            handler=handler,
        )
    except DatabaseUnavailable as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    status = 202 if result == "succeeded" else 409
    return JSONResponse({"status": result}, status_code=status)


@router.get("/calendar")
async def get_calendar(
    request: Request,
    month: str = Query(..., examples=["2026-11"]),
    _user: dict = Depends(require_user),
) -> list:
    year_text, month_text = month.split("-")
    calendar = await _container(request).calendar.snapshot()
    days = calendar.trading_days_in_month(int(year_text), int(month_text))
    trading = set(days)
    from calendar import monthrange

    _, last = monthrange(int(year_text), int(month_text))
    from datetime import date

    payload = []
    for day_num in range(1, last + 1):
        day = date(int(year_text), int(month_text), day_num)
        payload.append(
            {
                "date": day.isoformat(),
                "is_trading_day": day in trading,
                "note": None,
            }
        )
    return payload


@router.put("/risk/kill-switch")
async def kill_switch(body: KillBody, request: Request, principal: dict = Depends(require_owner)) -> dict:
    container = _container(request)
    try:
        version = await container.config.save(
            {"risk": {"kill_switch": body.enabled}},
            actor=principal["role"],
            reason="kill switch",
            dry_run=False,
        )
    except ConfigRejected as exc:
        return _rejected(exc)
    await _audit_config(container, principal, version)
    return {"enabled": body.enabled}


@router.get("/risk/live-checklist")
async def live_checklist(request: Request, _user: dict = Depends(require_user)) -> dict:
    cfg = await _container(request).config.effective()
    return checklist_view(cfg)


@router.put("/risk/mode")
async def set_mode(body: ModeBody, request: Request, principal: dict = Depends(require_owner)) -> Response:
    container = _container(request)
    cfg = await container.config.effective()
    if body.mode == "live":
        if body.confirmation != cfg.risk.live_confirmation_phrase:
            return JSONResponse(status_code=412, content={"detail": "confirmation required"})
        if cfg.broker.active == "paper" or not checklist_green(cfg):
            return JSONResponse(status_code=412, content={"detail": "checklist not green"})
    try:
        version = await container.config.save(
            {"risk": {"mode": body.mode}},
            actor=principal["role"],
            reason="mode",
            dry_run=False,
        )
    except ConfigRejected as exc:
        return JSONResponse(status_code=412, content={"errors": exc.errors})
    await _audit_config(container, principal, version)
    return JSONResponse({"mode": body.mode})


async def _readiness(container) -> dict:
    db_ok = await container.ping()
    try:
        states = await container.providers.list_all()
        breakers = [{"provider": row.provider, "state": row.breaker_state} for row in states]
    except Exception:
        db_ok = False
        breakers = []
    return {
        "status": "ok" if db_ok else "degraded",
        "db": db_ok,
        "scheduler": {
            "running": container.scheduler.running,
            "leader": container.scheduler.leader,
        },
        "breakers": breakers,
    }


@router.get("/health/live")
async def liveness() -> dict:
    return {"status": "ok"}


@router.get("/health/ready")
async def readiness(request: Request) -> JSONResponse:
    body = await _readiness(_container(request))
    return JSONResponse(body, status_code=200 if body["db"] else 503)


@router.get("/health")
async def health(request: Request) -> dict:
    return await _readiness(_container(request))


async def correlation_middleware(request: Request, call_next):
    from uuid import uuid4

    correlation = request.headers.get("x-correlation-id") or str(uuid4())
    bind_correlation(correlation)
    try:
        response = await call_next(request)
    finally:
        clear_correlation()
    response.headers["x-correlation-id"] = correlation
    response.headers["x-content-type-options"] = "nosniff"
    return response


async def rate_limit_middleware(request: Request, call_next):
    path = request.url.path
    if request.method in {"POST", "PUT", "PATCH", "DELETE"} and not path.endswith("/auth/login"):
        if "/health" not in path:
            container = _container(request)
            try:
                cfg = await container.config.effective()
                limit = cfg.ratelimit.api.write_per_min
            except Exception:
                limit = 60
            ip = request.client.host if request.client else "unknown"
            if not container.write_limiter.allow(ip, limit, 60):
                return JSONResponse({"detail": "rate_limited"}, status_code=429)
    return await call_next(request)


async def touch_session(request: Request, call_next):
    response = await call_next(request)
    principal = getattr(request.state, "principal", None)
    if principal and not principal.get("api_key"):
        container = _container(request)
        token = container.auth.touch(principal)
        cfg = await container.config.effective()
        response.set_cookie(
            COOKIE,
            token,
            httponly=True,
            samesite="strict",
            secure=cfg.auth.cookie_secure,
            max_age=cfg.auth.session_absolute_hours * 3600,
            path="/",
        )
    return response


def include_routes(app) -> None:
    app.include_router(router, prefix="/api/v1")
    app.middleware("http")(touch_session)
    app.middleware("http")(rate_limit_middleware)
    app.middleware("http")(correlation_middleware)
