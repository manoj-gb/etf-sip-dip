"""Ledger posts. Carry buckets are updated to match the entries."""

from __future__ import annotations

from app.domain.ledger.cash import CashEntry, books_balance
from app.domain.sip.stored import StoredCash


def as_entries(rows: list[StoredCash]) -> list[CashEntry]:
    return [CashEntry(row.type, row.amount_paise, row.balance_after_paise, row.ref, row.symbol) for row in rows]


def balanced(rows: list[StoredCash], carry_paise: int) -> bool:
    return books_balance(as_entries(rows), carry_paise)


async def post(
    repo: object,
    *,
    plan_id: int,
    entry_type: str,
    amount: int,
    ref: str,
    decision_id: str | None,
    symbol: str | None,
    ts: object,
) -> None:
    if amount == 0 or await repo.has_ref(ref):
        return
    rows = await repo.cash_for(plan_id)
    balance = (rows[-1].balance_after_paise if rows else 0) + amount
    await repo.add_cash(
        StoredCash(0, plan_id, entry_type, symbol, amount, balance, decision_id, ref, ts)
    )


async def post_decision_cash(repo: object, decision, ts: object) -> None:
    await post(
        repo,
        plan_id=decision.plan_id,
        entry_type="QUOTA_ACCRUAL",
        amount=decision.snapshot["result"]["quota_paise"],
        ref=f"{decision.id}:quota",
        decision_id=decision.id,
        symbol=None,
        ts=ts,
    )
    await post(
        repo,
        plan_id=decision.plan_id,
        entry_type="QUOTA_ACCRUAL",
        amount=decision.snapshot["result"]["pull_paise"],
        ref=f"{decision.id}:pull",
        decision_id=decision.id,
        symbol=None,
        ts=ts,
    )
    await post(
        repo,
        plan_id=decision.plan_id,
        entry_type="DEPLOYMENT",
        amount=-decision.snapshot["result"]["spent_paise"],
        ref=f"{decision.id}:deploy",
        decision_id=decision.id,
        symbol=None,
        ts=ts,
    )


async def refund_order(repo: object, order, amount: int, ts: object) -> None:
    if amount <= 0 or await repo.has_ref(f"{order.id}:refund"):
        return
    await post(
        repo,
        plan_id=order.plan_id,
        entry_type="REFUND_UNFILLED",
        amount=amount,
        ref=f"{order.id}:refund",
        decision_id=order.decision_id,
        symbol=order.symbol,
        ts=ts,
    )
    await repo.add_carry(order.plan_id, order.carry_bucket, amount)


async def post_charge(repo: object, order, fill_id: int, total: int, ts: object) -> None:
    await post(
        repo,
        plan_id=order.plan_id,
        entry_type="CHARGE",
        amount=-total,
        ref=f"{fill_id}:charge",
        decision_id=order.decision_id,
        symbol=order.symbol,
        ts=ts,
    )
    await post(
        repo,
        plan_id=order.plan_id,
        entry_type="ADJUSTMENT",
        amount=total,
        ref=f"{fill_id}:charge-offset",
        decision_id=order.decision_id,
        symbol=order.symbol,
        ts=ts,
    )
