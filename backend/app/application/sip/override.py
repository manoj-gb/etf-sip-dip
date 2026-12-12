"""Operator skip or force-buy. Audited, and refused outside the decision window."""

from __future__ import annotations

from app.application.sip.evaluate_day_job import evaluate_plan
from app.application.sip.place_orders import place_for_decision
from app.application.sip.reconcile import reconcile_all
from app.config.validators import checklist_green


class OverrideError(Exception):
    def __init__(self, code: str) -> None:
        self.code = code
        super().__init__(code)


async def apply_override(container, action: str, reason: str) -> object:
    if action not in {"skip", "force_buy"}:
        raise OverrideError("action")
    if not reason.strip():
        raise OverrideError("reason")
    cfg = await container.config.effective()
    now = container.clock.now_ist().time()
    if not (cfg.schedule.decision_window_start <= now <= cfg.schedule.order_cutoff):
        raise OverrideError("window")
    if cfg.risk.mode == "live" and not checklist_green(cfg):
        raise OverrideError("checklist")
    plans = [plan for plan in await container.sip.list_plans() if plan.status == "active"]
    if not plans:
        raise OverrideError("no_plan")
    plan = plans[0]
    today = container.clock.today_ist()
    if await container.sip.decision_on(plan.id, today) is not None:
        raise OverrideError("exists")
    decision = await evaluate_plan(
        container,
        plan.id,
        persist=True,
        force=action == "force_buy",
        manual_skip=action == "skip",
    )
    if decision is not None and action == "force_buy":
        await place_for_decision(container, decision)
        await reconcile_all(container)
    await container.audit.write(
        actor="owner",
        event_type="sip.override",
        entity_type="decision",
        entity_id=decision.id if decision is not None else str(plan.id),
        payload={"action": action, "reason": reason, "plan_id": plan.id},
        config_version=await container.config.version_id() or None,
    )
    return decision
