"""Create and version SIP plans. Basket symbols come from the screener draft."""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from app.domain.money import inr_to_paise
from app.domain.sip.stored import Allocation, Plan


class PlanError(Exception):
    def __init__(self, code: str) -> None:
        self.code = code
        super().__init__(code)


def _allocation(raw: dict, cfg) -> Allocation:
    target = Decimal(str(raw["target_weight"]))
    minimum = (
        Decimal(str(raw["min_weight"]))
        if "min_weight" in raw
        else min(Decimal(str(cfg.basket.default_min_weight)), target)
    )
    maximum = (
        Decimal(str(raw["max_weight"]))
        if "max_weight" in raw
        else max(Decimal(str(cfg.basket.default_max_weight)), target)
    )
    return Allocation(str(raw["symbol"]), target, minimum, maximum)


def _check(allocations: tuple[Allocation, ...]) -> None:
    if not allocations:
        raise PlanError("allocations")
    total = sum((item.target_weight for item in allocations), Decimal(0))
    if abs(total - Decimal(1)) > Decimal("0.001"):
        raise PlanError("weights")
    for item in allocations:
        if not item.min_weight <= item.target_weight <= item.max_weight:
            raise PlanError("bounds")


async def _known(container) -> set[str]:
    return {etf.symbol for etf in await container.universe.list_etfs()}


async def allocations_from(container, raw: list[dict] | None, cfg) -> tuple[Allocation, ...]:
    if not raw:
        draft = await container.universe.basket_legs()
        if not draft:
            raise PlanError("allocations")
        share = Decimal(1) / Decimal(len(draft))
        raw = [
            {"symbol": leg.symbol, "target_weight": share if leg.target_weight == 0 else leg.target_weight}
            for leg in draft
        ]
        if all(Decimal(str(item["target_weight"])) == 0 for item in raw):
            raw = [{"symbol": item["symbol"], "target_weight": share} for item in raw]
    allocations = tuple(_allocation(item, cfg) for item in raw)
    missing = {item.symbol for item in allocations} - await _known(container)
    if missing:
        raise PlanError("unknown_symbol")
    _check(allocations)
    return allocations


async def create_plan(container, body: dict, actor_version: int | None) -> Plan:
    cfg = await container.config.effective()
    allocations = await allocations_from(container, body.get("allocations"), cfg)
    plan = Plan(
        id=0,
        name=str(body["name"]),
        status="draft",
        monthly_budget_paise=inr_to_paise(int(body["monthly_budget_inr"])),
        start_date=_date(body.get("start_date")),
        end_date=_date(body.get("end_date")),
        config_version=actor_version,
        created_at=container.clock.now_utc(),
        allocations=allocations,
    )
    return await container.sip.insert_plan(plan)


async def update_plan(container, plan_id: int, body: dict) -> Plan:
    plan = await container.sip.get_plan(plan_id)
    if plan is None:
        raise PlanError("missing")
    cfg = await container.config.effective()
    calendar = await container.calendar.snapshot()
    allocations = await allocations_from(container, body.get("allocations"), cfg)
    plan.pending_budget_paise = inr_to_paise(int(body["monthly_budget_inr"]))
    plan.pending_allocations = allocations
    plan.pending_effective = calendar.next_trading_day(container.clock.today_ist())
    if body.get("name"):
        plan.name = str(body["name"])
    await container.sip.save_plan(plan)
    return plan


async def activate_plan(container, plan_id: int) -> Plan:
    plan = await container.sip.get_plan(plan_id)
    if plan is None:
        raise PlanError("missing")
    plan.status = "active"
    await container.sip.save_plan(plan)
    return plan


async def apply_pending(container, plan: Plan, today: date) -> Plan:
    if plan.pending_effective is None or today < plan.pending_effective:
        return plan
    if plan.pending_budget_paise is not None:
        plan.monthly_budget_paise = plan.pending_budget_paise
    if plan.pending_allocations is not None:
        plan.allocations = plan.pending_allocations
    plan.pending_budget_paise = None
    plan.pending_allocations = None
    plan.pending_effective = None
    await container.sip.save_plan(plan)
    return plan


def _date(value: object) -> date | None:
    if not value:
        return None
    return date.fromisoformat(str(value))
