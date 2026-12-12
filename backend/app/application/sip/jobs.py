"""SIP work on the existing schedule keys. No new clock times."""

from __future__ import annotations

from app.application.sip.books import balanced
from app.application.sip.evaluate_day_job import evaluate_plan
from app.application.sip.place_orders import cancel_open, place_for_decision
from app.application.sip.reconcile import reconcile_all
from app.application.sip.replay import replay_all


async def run_scheduled(container, name: str) -> None:
    if name == "pre_check":
        await pre_check(container)
    elif name == "decision_window":
        await decide_all(container)
    elif name == "order_cutoff":
        await cancel_open(container)
        await reconcile_all(container)
    elif name == "reconcile":
        await reconcile_all(container)
        await replay_all(container)
        await check_invariants(container)


async def pre_check(container) -> None:
    plans = [plan for plan in await container.sip.list_plans() if plan.status == "active"]
    for plan in plans:
        for alloc in plan.allocations:
            try:
                await container.market.quote(alloc.symbol)
            except Exception:
                await container.notifier.send("error", f"no quote for {alloc.symbol}")


async def check_invariants(container) -> bool:
    """Nightly check on the reconcile schedule. A break is reported, not repaired."""
    ok = True
    for plan in await container.sip.list_plans():
        carry = sum((await container.sip.carry_of(plan.id)).values())
        if balanced(await container.sip.cash_for(plan.id), carry):
            continue
        ok = False
        await container.notifier.send("error", f"cash invariant broken for plan {plan.id}")
    return ok


async def decide_all(container) -> list:
    made = []
    for plan in await container.sip.list_plans():
        if plan.status != "active":
            continue
        decision = await evaluate_plan(container, plan.id, persist=True)
        if decision is None:
            continue
        if decision.verdict in {"BUY", "FORCED_BUY"}:
            await place_for_decision(container, decision)
            await reconcile_all(container)
        made.append(decision)
    return made
