"""Foundation HTTP routes. Shapes follow specs/001-foundation/contracts/openapi.yaml."""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime, timedelta
from itertools import count
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from fastapi.responses import JSONResponse, PlainTextResponse
from pydantic import BaseModel, Field

from app.application.config_alerts import format_config_change_message
from app.application.etf.query import stale_state
from app.application.run_job import DatabaseUnavailable, run_job
from app.application.schedule import next_daily_run, next_retrain, scheduled_time, trigger_specs
from app.config.models import ApiLimit
from app.config.validators import ConfigRejected, checklist_green, checklist_view
from app.core.logging import bind_correlation, clear_correlation
from app.domain.etf.fuzzy import fuzzy_contains
from app.domain.records import ConfigVersion

router = APIRouter()
COOKIE = "insider_session"


class LoginBody(BaseModel):
    password: str = Field(description="ADMIN_PASSWORD, or VIEWER_PASSWORD when that one is set.")
    totp: str | None = Field(default=None, description="Six-digit code. Required only when TOTP_SECRET is set.")


class ConfigBody(BaseModel):
    changes: dict = Field(description="Partial config groups merged over config.yaml.")
    reason: str | None = Field(default=None, description="Stored on the config version and the audit event.")


class KillBody(BaseModel):
    enabled: bool = Field(description="True blocks new decisions.")


class ModeBody(BaseModel):
    mode: str = Field(description="paper or live.")
    confirmation: str | None = Field(default=None, description="Required phrase when switching to live.")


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


@router.post("/auth/login", tags=["Auth"], summary="Log in")
async def login(body: LoginBody, request: Request, response: Response) -> dict:
    """Check the password and set the insider_session cookie. Returns owner or viewer."""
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


@router.get("/config", tags=["Config"], summary="Read the effective config")
async def get_config(request: Request, _user: dict = Depends(require_user)) -> dict:
    """The merged config the process is using. Secrets are masked."""
    cfg = await _container(request).config.effective()
    return cfg.model_dump(mode="json")


@router.put("/config", tags=["Config"], summary="Save a config change")
async def put_config(
    body: ConfigBody,
    request: Request,
    dry_run: bool = Query(default=False, description="Validate only. Does not store a version."),
    principal: dict = Depends(require_owner),
) -> Response:
    """Merge a partial change and store a new version. dry_run=true validates and does not save."""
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


@router.get("/config/versions", tags=["Config"], summary="List config versions")
async def config_versions(request: Request, _user: dict = Depends(require_user)) -> list:
    """Every saved config change, newest last."""
    rows = await _container(request).config.history()
    return [_version(row) for row in rows]


@router.post(
    "/config/versions/{version_id}/rollback",
    tags=["Config"],
    summary="Restore a previous config version",
)
async def rollback(version_id: int, request: Request, principal: dict = Depends(require_owner)) -> Response:
    """Copy that version back into effect and record it as a new version."""
    container = _container(request)
    try:
        version = await container.config.rollback(version_id, actor=principal["role"])
    except KeyError:
        raise HTTPException(status_code=404, detail="version not found") from None
    except ConfigRejected as exc:
        return _rejected(exc)
    await _audit_config(container, principal, version)
    return JSONResponse(_version(version), status_code=201)


@router.get("/config/export", tags=["Config"], summary="Download config as YAML")
async def export_config(request: Request, _user: dict = Depends(require_user)) -> PlainTextResponse:
    """The effective config as YAML. Secret values are left out."""
    text = await _container(request).config.export_yaml()
    return PlainTextResponse(text, media_type="application/yaml")


@router.post("/config/import", tags=["Config"], summary="Replace config from YAML")
async def import_config(request: Request, principal: dict = Depends(require_owner)) -> Response:
    """Validate a YAML body the same way a save does, then store it as a new version."""
    container = _container(request)
    raw = (await request.body()).decode()
    try:
        version = await container.config.import_yaml(raw, actor=principal["role"])
    except ConfigRejected as exc:
        return _rejected(exc)
    await _audit_config(container, principal, version)
    return JSONResponse(_version(version))


@router.get("/audit", tags=["Audit"], summary="Read the audit log")
async def query_audit(
    request: Request,
    start: datetime | None = Query(default=None, alias="from", description="Inclusive start, UTC."),
    end: datetime | None = Query(default=None, alias="to", description="Inclusive end, UTC."),
    event_type: str | None = Query(default=None, description="Exact event type, such as config.changed."),
    entity_id: str | None = Query(default=None, description="Id of the entity the event is about."),
    correlation_id: str | None = Query(default=None, description="Request id shared by events from one call."),
    cursor: int | None = Query(default=None, description="Return rows after this audit id."),
    limit: int = Query(default=100, le=500, description="Page size. Maximum 500."),
    _user: dict = Depends(require_user),
) -> dict:
    """Append-only events. Rows are never updated or deleted."""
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


@router.get("/jobs", tags=["Jobs"], summary="List scheduled jobs")
async def list_jobs(request: Request, _user: dict = Depends(require_user)) -> list:
    """Each job's clock time, next run, and the status of its last run."""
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


@router.post("/jobs/{name}/run", tags=["Jobs"], summary="Run one job now")
async def run_named_job(name: str, request: Request, _user: dict = Depends(require_owner)) -> Response:
    """Owner only. eod_data loads saved ETF files. metrics_refresh recomputes screener numbers."""
    container = _container(request)
    cfg = await container.config.effective()
    if cfg.risk.mode == "live" and not checklist_green(cfg):
        raise HTTPException(status_code=403, detail="live checklist is not green")
    aliases = {"sip_decide": "decision_window", "sip_pre_check": "pre_check", "sip_reconcile": "reconcile"}
    name = aliases.get(name, name)
    known = {str(spec["id"]) for spec in trigger_specs(cfg)}
    if name not in known:
        raise HTTPException(status_code=404, detail="unknown job")
    calendar = await container.calendar.snapshot()

    async def handler(_ctx: object) -> None:
        from app.application.calendar_jobs import run_scheduled as run_calendar
        from app.application.etf.jobs import run_scheduled as run_etf
        from app.application.ml.jobs import run_scheduled as run_ml
        from app.application.sip.jobs import run_scheduled as run_sip

        await run_calendar(container, name)
        await run_etf(container, name)
        await run_sip(container, name)
        await run_ml(container, name)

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


@router.get("/calendar", tags=["Calendar"], summary="Trading days in a month")
async def get_calendar(
    request: Request,
    month: str = Query(..., examples=["2026-11"], description="Year and month, YYYY-MM."),
    _user: dict = Depends(require_user),
) -> list:
    """One row per day. is_trading_day follows the holiday calendar in config."""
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


class DemoOrderBody(BaseModel):
    symbol: str = Field(description="ETF symbol for the UI playground demo order.")
    amount_inr: str = Field(description="Notional amount in INR as a decimal string.")


_demo_orders: list[dict] = []
_demo_orders_by_idempotency: dict[str, dict] = {}
_demo_order_ids = count(1001)
_demo_order_lock = asyncio.Lock()
_kill_switch_by_idempotency: dict[str, dict] = {}
_kill_switch_lock = asyncio.Lock()
_KILL_SWITCH_IDEMPOTENCY_EVENT = "kill_switch.idempotency"


def _next_demo_order_id() -> str:
    return f"ORD-{next(_demo_order_ids)}"


@router.get("/orders/demo", tags=["UI"], summary="List demo orders for the async-action playground")
async def list_demo_orders(_user: dict = Depends(require_user)) -> list:
    """In-memory demo orders for the React playground; not the SIP ledger."""
    return list(_demo_orders)


@router.post("/orders/demo", tags=["UI"], summary="Place a demo order (playground single-flight demo)")
async def place_demo_order(
    body: DemoOrderBody,
    request: Request,
    _user: dict = Depends(require_owner),
) -> dict:
    """Honours Idempotency-Key so retries after ambiguous failures do not create duplicates."""
    idem = request.headers.get("idempotency-key") or request.headers.get("Idempotency-Key")
    async with _demo_order_lock:
        if idem and idem in _demo_orders_by_idempotency:
            return {"order": _demo_orders_by_idempotency[idem]}
        created = {
            "id": _next_demo_order_id(),
            "symbol": body.symbol,
            "amount_inr": body.amount_inr,
            "status": "FILLED",
            "created_at": datetime.now(UTC).isoformat(),
        }
        _demo_orders.insert(0, created)
        if idem:
            _demo_orders_by_idempotency[idem] = created
        return {"order": created}


_SEARCH_PAGES: tuple[tuple[str, str, str], ...] = (
    ("overview", "Overview", "/overview"),
    ("screener", "Screener", "/screener"),
    ("sip-plan", "SIP Plan", "/sip-plan"),
    ("journal", "Journal", "/journal"),
    ("ledger", "Ledger", "/ledger"),
    ("model-lab", "Model Lab", "/model-lab"),
    ("backtests", "Backtests", "/backtests"),
    ("strategy-lab", "Strategy Lab", "/strategy-lab"),
    ("settings", "Settings", "/settings"),
    ("gallery", "Gallery", "/gallery"),
    ("playground", "Action Demo", "/playground"),
    ("tokens", "Tokens", "/"),
)


def _minutes(value: object) -> int:
    if hasattr(value, "hour") and hasattr(value, "minute"):
        return int(value.hour) * 60 + int(value.minute)
    parts = str(value).split(":")
    return int(parts[0]) * 60 + int(parts[1])


def _shell_session_hours(now_ist: datetime, cfg) -> tuple[object, object]:
    today = now_ist.date()
    sessions = [session for session in cfg.market.special_sessions if session.date == today]
    if not sessions:
        return cfg.market.open, cfg.market.close
    minutes = now_ist.hour * 60 + now_ist.minute
    for session in sessions:
        if _minutes(session.open) <= minutes < _minutes(session.close):
            return session.open, session.close
    return sessions[0].open, sessions[0].close


def _shell_market_status(now_ist: datetime, cfg, calendar) -> str:
    if not calendar.verified or not calendar.is_trading_day(now_ist.date()):
        return "closed"
    session_open, session_close = _shell_session_hours(now_ist, cfg)
    minutes = now_ist.hour * 60 + now_ist.minute
    open_minutes = _minutes(session_open)
    close_minutes = _minutes(session_close)
    if minutes < open_minutes or minutes >= close_minutes:
        return "closed"
    cutoff = _minutes(cfg.schedule.order_cutoff)
    window_start = _minutes(cfg.schedule.decision_window_start)
    if open_minutes <= cutoff < close_minutes and minutes >= cutoff:
        return "post_cutoff"
    if open_minutes <= window_start < close_minutes and minutes >= window_start:
        return "decision_window"
    return "open"


async def _shell_stale_data(container, cfg, calendar) -> tuple[bool, datetime | None]:
    runs = await container.universe.ingest_runs()
    stale, last = stale_state(runs, container.clock.now_utc(), cfg.screener.stale_after_hours)
    if not calendar.verified:
        return True, last
    ready = await _readiness(container)
    if not ready["db"] or any(row["state"] != "closed" for row in ready["breakers"]):
        return True, last
    return stale, last


@router.get("/shell/status", tags=["UI"], summary="Data for the top bar")
async def shell_status(request: Request, _user: dict = Depends(require_user)) -> dict:
    """Mode, kill switch, IST clock, calendar-aware market status, and quote freshness."""
    container = _container(request)
    cfg = await container.config.effective()
    calendar = await container.calendar.snapshot()
    zone = ZoneInfo(cfg.market.timezone)
    now_ist = container.clock.now_utc().astimezone(zone)
    stale, quotes_updated_at = await _shell_stale_data(container, cfg, calendar)
    return {
        "mode": cfg.risk.mode,
        "kill_switch": cfg.risk.kill_switch,
        "market_status": _shell_market_status(now_ist, cfg, calendar),
        "now_ist": now_ist.isoformat(),
        "stale_data": stale,
        "quotes_updated_at": quotes_updated_at.isoformat() if quotes_updated_at else None,
    }


@router.get("/search", tags=["UI"], summary="Global search across ETFs, decisions, pages")
async def search(
    request: Request,
    q: str = Query(..., min_length=1),
    _user: dict = Depends(require_user),
) -> dict:
    """Match pages, ETF symbol/name, and decision id or verdict."""
    needle = q.strip().lower()
    items: list[dict] = []
    for page_id, label, path in _SEARCH_PAGES:
        if fuzzy_contains(f"{label} {page_id} {path}", needle):
            items.append({"kind": "page", "id": page_id, "label": label, "path": path})
    container = _container(request)
    for etf in await container.universe.list_etfs():
        haystack = f"{etf.symbol} {etf.name} {etf.underlying_index}"
        if fuzzy_contains(haystack, needle):
            items.append(
                {
                    "kind": "etf",
                    "id": etf.symbol,
                    "label": f"{etf.symbol} · {etf.name}",
                    "path": f"/screener/{etf.symbol}",
                }
            )
    remaining = max(0, 20 - len(items))
    if remaining:
        for decision in await container.sip.search_decisions(needle, remaining):
            items.append(
                {
                    "kind": "decision",
                    "id": decision.id,
                    "label": f"{decision.trading_date.isoformat()} {decision.verdict}",
                    "path": "/journal",
                }
            )
    return {"items": items[:20]}


async def _kill_switch_idempotency_lookup(container, idem: str | None) -> dict | None:
    if not idem:
        return None
    cached = _kill_switch_by_idempotency.get(idem)
    if cached is not None:
        return cached
    events, _ = await container.audit.query(
        start=None,
        end=None,
        event_type=_KILL_SWITCH_IDEMPOTENCY_EVENT,
        entity_id=idem,
        correlation_id=None,
        cursor=None,
        limit=1,
    )
    if not events:
        return None
    stored = {"enabled": bool(events[0].payload.get("enabled"))}
    _kill_switch_by_idempotency[idem] = stored
    return stored


async def _kill_switch_idempotency_remember(
    container, principal: dict, idem: str | None, enabled: bool, config_version: int | None
) -> dict:
    result = {"enabled": enabled}
    if not idem:
        return result
    _kill_switch_by_idempotency[idem] = result
    await container.audit.write(
        actor=principal.get("role", "owner"),
        event_type=_KILL_SWITCH_IDEMPOTENCY_EVENT,
        entity_type="kill_switch",
        entity_id=idem,
        payload={"enabled": enabled},
        config_version=config_version,
    )
    return result


@router.put("/risk/kill-switch", tags=["Risk"], summary="Turn the kill switch on or off")
async def kill_switch(body: KillBody, request: Request, principal: dict = Depends(require_owner)) -> Response:
    """Owner only. While enabled, the engine does not make new decisions."""
    container = _container(request)
    idem = request.headers.get("idempotency-key") or request.headers.get("Idempotency-Key")
    async with _kill_switch_lock:
        cached = await _kill_switch_idempotency_lookup(container, idem)
        if cached is not None:
            if cached["enabled"] is not body.enabled:
                return JSONResponse(
                    status_code=409,
                    content={"detail": "idempotency key reused with a different kill-switch payload"},
                )
            return cached
        current = await container.config.effective()
        if current.risk.kill_switch is body.enabled:
            return await _kill_switch_idempotency_remember(
                container, principal, idem, body.enabled, await container.config.version_id()
            )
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
        return await _kill_switch_idempotency_remember(container, principal, idem, body.enabled, version.id)


@router.get("/risk/live-checklist", tags=["Risk"], summary="Read the live-trading checklist")
async def live_checklist(request: Request, _user: dict = Depends(require_user)) -> dict:
    """Each check that must be green before the mode can leave paper."""
    cfg = await _container(request).config.effective()
    return checklist_view(cfg)


@router.put("/risk/mode", tags=["Risk"], summary="Switch between paper and live")
async def set_mode(body: ModeBody, request: Request, principal: dict = Depends(require_owner)) -> Response:
    """Live is refused until every checklist item is green and the confirmation phrase matches."""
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


@router.get("/health/live", tags=["Health"], summary="Liveness")
async def liveness() -> dict:
    """The process is up. Does not check the database."""
    return {"status": "ok"}


@router.get("/health/ready", tags=["Health"], summary="Readiness")
async def readiness(request: Request) -> JSONResponse:
    """Database, scheduler, and broker circuit breakers. 503 when the database is down."""
    body = await _readiness(_container(request))
    return JSONResponse(body, status_code=200 if body["db"] else 503)


@router.get("/health", tags=["Health"], summary="Health")
async def health(request: Request) -> dict:
    """Same body as readiness, always returned with status 200."""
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
                limit = ApiLimit().write_per_min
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
    from app.api.backtests import router as backtest_router
    from app.api.etf import router as etf_router
    from app.api.ml import router as ml_router
    from app.api.sip import router as sip_router

    app.include_router(router, prefix="/api/v1")
    app.include_router(etf_router, prefix="/api/v1")
    app.include_router(sip_router, prefix="/api/v1")
    app.include_router(ml_router, prefix="/api/v1")
    app.include_router(backtest_router, prefix="/api/v1")
    app.middleware("http")(touch_session)
    app.middleware("http")(rate_limit_middleware)
    app.middleware("http")(correlation_middleware)
