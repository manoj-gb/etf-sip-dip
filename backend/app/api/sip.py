"""SIP plan, journal, and ledger routes."""

from __future__ import annotations

from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel, Field

from app.api.http import require_owner, require_user
from app.application.sip.evaluate_day_job import evaluate_plan
from app.application.sip.override import OverrideError, apply_override
from app.application.sip.plan_service import PlanError, activate_plan, create_plan, update_plan
from app.application.sip.queries import cash_view, csv_for, decision_view, holdings_view, inr, plan_view
from app.application.sip.replay import replay_decision
from app.domain.money import inr_to_paise

router = APIRouter()


class PlanBody(BaseModel):
    name: str
    monthly_budget_inr: int = Field(ge=0)
    allocations: list[dict] = Field(default_factory=list)
    start_date: str | None = None
    end_date: str | None = None


class OverrideBody(BaseModel):
    action: str
    reason: str


def _container(request: Request):
    return request.app.state.container


def _plan_error(exc: PlanError) -> HTTPException:
    status = 404 if exc.code == "missing" else 422
    return HTTPException(status_code=status, detail=exc.code)


@router.get("/plans", tags=["SIP"], summary="List plans")
async def list_plans(request: Request, _user: dict = Depends(require_user)) -> list:
    container = _container(request)
    rows = []
    for plan in await container.sip.list_plans():
        month = await container.sip.month_for(plan.id, container.clock.today_ist().strftime("%Y-%m"))
        rows.append(plan_view(plan, month))
    return rows


@router.post("/plans", tags=["SIP"], summary="Create a draft plan")
async def post_plan(body: PlanBody, request: Request, _user: dict = Depends(require_owner)) -> dict:
    container = _container(request)
    try:
        plan = await create_plan(container, body.model_dump(), await container.config.version_id() or None)
    except PlanError as exc:
        raise _plan_error(exc) from exc
    return plan_view(plan, None)


@router.get("/plans/{plan_id}", tags=["SIP"], summary="One plan with its month")
async def get_plan(plan_id: int, request: Request, _user: dict = Depends(require_user)) -> dict:
    container = _container(request)
    plan = await container.sip.get_plan(plan_id)
    if plan is None:
        raise HTTPException(status_code=404, detail="missing")
    month = await container.sip.month_for(plan.id, container.clock.today_ist().strftime("%Y-%m"))
    return plan_view(plan, month)


@router.put("/plans/{plan_id}", tags=["SIP"], summary="Update a plan from the next trading day")
async def put_plan(plan_id: int, body: PlanBody, request: Request, _user: dict = Depends(require_owner)) -> dict:
    container = _container(request)
    try:
        plan = await update_plan(container, plan_id, body.model_dump())
    except PlanError as exc:
        raise _plan_error(exc) from exc
    return plan_view(plan, None)


@router.post("/plans/{plan_id}/activate", tags=["SIP"], summary="Activate a plan")
async def post_activate(plan_id: int, request: Request, _user: dict = Depends(require_owner)) -> dict:
    container = _container(request)
    try:
        plan = await activate_plan(container, plan_id)
    except PlanError as exc:
        raise _plan_error(exc) from exc
    return plan_view(plan, None)


@router.post("/plans/{plan_id}/preview", tags=["SIP"], summary="Dry-run today's decision")
async def preview(plan_id: int, request: Request, _user: dict = Depends(require_owner)) -> dict:
    container = _container(request)
    decision = await evaluate_plan(container, plan_id, persist=False)
    if decision is None:
        raise HTTPException(status_code=404, detail="missing")
    return decision_view(decision, [], [])


@router.get("/plans/{plan_id}/calendar", tags=["SIP"], summary="Month calendar of decisions")
async def calendar(
    plan_id: int,
    request: Request,
    month: str = Query(..., examples=["2026-11"]),
    _user: dict = Depends(require_user),
) -> list:
    container = _container(request)
    plan = await container.sip.get_plan(plan_id)
    if plan is None:
        raise HTTPException(status_code=404, detail="missing")
    year_text, month_text = month.split("-")
    year, month_num = int(year_text), int(month_text)
    trading = await container.calendar.snapshot()
    trading_days = set(trading.trading_days_in_month(year, month_num))
    decisions = {
        row.trading_date: row.verdict
        for row in await container.sip.list_decisions(plan_id)
        if row.trading_date.year == year and row.trading_date.month == month_num
    }
    from calendar import monthrange

    _, last = monthrange(year, month_num)
    payload = []
    for day_num in range(1, last + 1):
        day = date(year, month_num, day_num)
        payload.append(
            {
                "date": day.isoformat(),
                "trading": day in trading_days,
                "verdict": decisions.get(day),
            }
        )
    return payload


@router.get("/decisions", tags=["SIP"], summary="List decisions")
async def list_decisions(
    request: Request,
    plan_id: int | None = None,
    verdict: str | None = None,
    _user: dict = Depends(require_user),
) -> list:
    container = _container(request)
    rows = await container.sip.list_decisions(plan_id)
    if verdict:
        rows = [row for row in rows if row.verdict == verdict]
    return [decision_view(row, await container.sip.orders_for(row.id), []) for row in rows]


@router.get("/decisions/{decision_id}", tags=["SIP"], summary="One decision with orders")
async def get_decision(decision_id: str, request: Request, _user: dict = Depends(require_user)) -> dict:
    container = _container(request)
    row = await container.sip.decision_by_id(decision_id)
    if row is None:
        raise HTTPException(status_code=404, detail="missing")
    orders = await container.sip.orders_for(row.id)
    fills = []
    for order in orders:
        fills.extend(await container.sip.fills_for(order.id))
    return decision_view(row, orders, fills)


@router.post("/decisions/{decision_id}/replay", tags=["SIP"], summary="Replay a decision from its snapshot")
async def post_replay(decision_id: str, request: Request, _user: dict = Depends(require_owner)) -> dict:
    container = _container(request)
    outcome = await replay_decision(container, decision_id)
    if outcome["status"] == "missing":
        raise HTTPException(status_code=404, detail="missing")
    return outcome


@router.post("/decisions/today/override", tags=["SIP"], summary="Skip today or force a buy")
async def post_override(body: OverrideBody, request: Request, _user: dict = Depends(require_owner)) -> dict:
    container = _container(request)
    try:
        decision = await apply_override(container, body.action, body.reason)
    except OverrideError as exc:
        raise HTTPException(status_code=409, detail=exc.code) from exc
    if decision is None:
        raise HTTPException(status_code=404, detail="missing")
    return decision_view(decision, await container.sip.orders_for(decision.id), [])


@router.get("/orders", tags=["SIP"], summary="Orders")
async def list_orders(request: Request, _user: dict = Depends(require_user)) -> list:
    container = _container(request)
    return [_order(row) for row in await container.sip.list_orders()]


@router.get("/fills", tags=["SIP"], summary="Fills with charges")
async def list_fills(request: Request, _user: dict = Depends(require_user)) -> list:
    container = _container(request)
    charges = {row.fill_id: row for row in await container.sip.list_charges()}
    rows = []
    for fill in await container.sip.list_fills():
        bill = charges.get(fill.id)
        rows.append(
            {
                "id": fill.id,
                "order_id": fill.order_id,
                "qty": fill.qty,
                "price_inr": inr(fill.price_paise),
                "charges_inr": None if bill is None else inr(bill.total_paise),
            }
        )
    return rows


@router.get("/holdings", tags=["SIP"], summary="Holdings with P&L and XIRR")
async def list_holdings(request: Request, _user: dict = Depends(require_user)) -> list:
    container = _container(request)
    lots = await container.sip.list_lots()
    prices: dict[str, int] = {}
    for lot in lots:
        bars = await container.universe.bars_for(lot.symbol)
        if bars:
            prices[lot.symbol] = inr_to_paise(bars[-1].close)
    return holdings_view(lots, prices, container.clock.today_ist())


@router.get("/lots", tags=["SIP"], summary="FIFO lots")
async def list_lots(request: Request, _user: dict = Depends(require_user)) -> list:
    container = _container(request)
    return [
        {
            "id": lot.id,
            "symbol": lot.symbol,
            "open_qty": lot.open_qty,
            "remaining_qty": lot.remaining_qty,
            "cost_inr": inr(lot.cost_price_paise),
            "acquired": lot.acquired.isoformat(),
        }
        for lot in await container.sip.list_lots()
    ]


@router.get("/ledger/cash", tags=["SIP"], summary="Cash ledger and the invariant")
async def cash(request: Request, plan_id: int | None = None, _user: dict = Depends(require_user)) -> dict:
    container = _container(request)
    plans = await container.sip.list_plans()
    chosen = plan_id or (plans[0].id if plans else None)
    if chosen is None:
        return {"balanced": True, "carry_inr": 0, "entries": []}
    rows = await container.sip.cash_for(chosen)
    carry = sum((await container.sip.carry_of(chosen)).values())
    return cash_view(rows, carry)


@router.get("/ledger/export.csv", tags=["SIP"], summary="CSV export")
async def export_csv(
    request: Request,
    table: str = Query(...),
    _user: dict = Depends(require_user),
) -> PlainTextResponse:
    container = _container(request)
    try:
        text = csv_for(table, await _table(container, table))
    except ValueError as exc:
        raise HTTPException(status_code=422, detail="unknown table") from exc
    return PlainTextResponse(text, media_type="text/csv")


def _order(row) -> dict:
    return {
        "id": row.id,
        "decision_id": row.decision_id,
        "symbol": row.symbol,
        "side": row.side,
        "qty": row.qty,
        "limit_price_inr": inr(row.limit_price_paise),
        "status": row.status,
        "spend_inr": inr(row.spend_paise),
    }


async def _table(container, name: str) -> list[dict]:
    if name == "orders":
        return [_order(row) for row in await container.sip.list_orders()]
    if name == "fills":
        return [
            {"id": row.id, "order_id": row.order_id, "qty": row.qty, "price_paise": row.price_paise}
            for row in await container.sip.list_fills()
        ]
    if name == "lots":
        return [
            {"id": row.id, "symbol": row.symbol, "remaining_qty": row.remaining_qty, "cost_paise": row.cost_price_paise}
            for row in await container.sip.list_lots()
        ]
    if name == "cash":
        return [
            {"id": row.id, "type": row.type, "amount_paise": row.amount_paise, "ref": row.ref}
            for row in await container.sip.cash_for_all()
        ]
    if name == "charges":
        return [
            {"fill_id": row.fill_id, "total_paise": row.total_paise, "schedule": row.schedule_name}
            for row in await container.sip.list_charges()
        ]
    raise ValueError(name)
