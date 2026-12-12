"""Run one plan for one trading day and store the snapshot."""

from __future__ import annotations

from datetime import date
from uuid import uuid4

from app.application.ml.predict_day import predict_for_decision, votes_from
from app.application.sip.books import post_decision_cash
from app.application.sip.inputs import build_day_input
from app.application.sip.plan_service import apply_pending
from app.domain.sip.evaluate_day import evaluate_day
from app.domain.sip.snapshot import dump_input, dump_result
from app.domain.sip.stored import MonthState, StoredDecision


def _in_range(plan, today: date) -> bool:
    if plan.start_date is not None and today < plan.start_date:
        return False
    if plan.end_date is not None and today > plan.end_date:
        return False
    return True


async def _open_month(container, plan, today: date, cfg) -> None:
    key = today.strftime("%Y-%m")
    existing = await container.sip.month_for(plan.id, key)
    if existing is not None:
        return
    calendar = await container.calendar.snapshot()
    trading_days = calendar.trading_days_in_month(today.year, today.month)
    if not cfg.sip.rollover_unspent_month_end:
        carry = await container.sip.carry_of(plan.id)
        total = sum(carry.values())
        if total:
            from app.application.sip.books import post

            await post(
                container.sip,
                plan_id=plan.id,
                entry_type="MONTH_ROLLOVER",
                amount=-total,
                ref=f"{plan.id}:{key}:rollover",
                decision_id=None,
                symbol=None,
                ts=container.clock.now_utc(),
            )
            await container.sip.save_carry(plan.id, {})
    await container.sip.save_month(MonthState(plan.id, key, plan.monthly_budget_paise, 0, len(trading_days)))


async def evaluate_plan(
    container,
    plan_id: int,
    *,
    persist: bool,
    force: bool = False,
    manual_skip: bool = False,
    today: date | None = None,
) -> StoredDecision | None:
    plan = await container.sip.get_plan(plan_id)
    if plan is None:
        return None
    cfg = await container.config.effective()
    today = today or container.clock.today_ist()
    plan = await apply_pending(container, plan, today)
    if persist:
        existing = await container.sip.decision_on(plan.id, today)
        if existing is not None:
            return existing
    if persist:
        await _open_month(container, plan, today, cfg)
    if not _in_range(plan, today):
        decision = _stored(
            plan,
            today,
            container,
            "SKIP",
            [{"code": "OUT_OF_RANGE", "message": "outside the plan dates", "etf": None}],
        )
        return await _keep(container, decision, persist, cfg)
    forecasts: list[dict] = []
    if persist:
        try:
            forecasts = await predict_for_decision(container, plan, None, trading_date=today)
        except Exception:
            await container.notifier.send("error", "shadow predictions failed")
    day = await build_day_input(
        container,
        plan,
        today,
        cfg,
        force=force,
        manual_skip=manual_skip,
        votes=votes_from(forecasts),
    )
    result = evaluate_day(day)
    snapshot = {"input": dump_input(day), "result": dump_result(result)}
    decision = StoredDecision(
        id=str(uuid4()),
        plan_id=plan.id,
        trading_date=today,
        verdict=result.verdict,
        reasons=snapshot["result"]["reasons"],
        snapshot=snapshot,
        per_etf=snapshot["result"]["per_etf"],
        carry_before={key: amount for key, amount in result.carry_before},
        carry_after={key: amount for key, amount in result.carry_after},
        model_votes=snapshot["input"]["votes"],
        config_version=await container.config.version_id() or None,
        evaluated_at=container.clock.now_utc(),
    )
    if not persist:
        return decision
    stored = await container.sip.insert_decision(decision)
    if stored.id != decision.id:
        return stored
    for row in forecasts:
        container.ml.save_prediction({**row, "decision_id": decision.id})
    await container.sip.save_carry(plan.id, decision.carry_after)
    await post_decision_cash(container.sip, decision, container.clock.now_utc())
    accrued_spent = decision.snapshot["result"]["spent_paise"]
    month = await container.sip.month_for(plan.id, today.strftime("%Y-%m"))
    if month is not None:
        month.deployed_paise += accrued_spent
        month.budget_paise = plan.monthly_budget_paise
        await container.sip.save_month(month)
    version = decision.config_version
    await container.audit.write(
        actor="system",
        event_type="sip.decision",
        entity_type="decision",
        entity_id=decision.id,
        payload={"verdict": decision.verdict, "reasons": decision.reasons, "plan_id": plan.id},
        config_version=version,
    )
    await container.notifier.send("decision", f"{plan.name} {decision.verdict} on {today.isoformat()}")
    return decision


def _stored(plan, today, container, verdict: str, reasons: list) -> StoredDecision:
    result = {"verdict": verdict, "reasons": reasons, "quota_paise": 0, "pull_paise": 0, "spent_paise": 0}
    return StoredDecision(
        id=str(uuid4()),
        plan_id=plan.id,
        trading_date=today,
        verdict=verdict,
        reasons=reasons,
        snapshot={"input": {}, "result": result},
        per_etf=[],
        carry_before={},
        carry_after={},
        model_votes=[],
        config_version=None,
        evaluated_at=container.clock.now_utc(),
    )


async def _keep(container, decision: StoredDecision, persist: bool, cfg) -> StoredDecision:
    if not persist:
        return decision
    existing = await container.sip.decision_on(decision.plan_id, decision.trading_date)
    if existing is not None:
        return existing
    return await container.sip.insert_decision(decision)
