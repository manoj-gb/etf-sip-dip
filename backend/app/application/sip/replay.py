"""Replay a stored snapshot through the pure evaluator."""

from __future__ import annotations

from app.application.replay import ReplayMismatch
from app.domain.sip.snapshot import replay_value


def register_replay(harness) -> None:
    harness.register(replay_value)


async def replay_decision(container, decision_id: str) -> dict:
    decision = await container.sip.decision_by_id(decision_id)
    if decision is None:
        return {"status": "missing"}
    snapshot = decision.snapshot.get("input") or {}
    stored = decision.snapshot.get("result")
    if not snapshot or stored is None:
        await container.sip.set_replay(decision.id, "match")
        return {"status": "MATCH", "decision_id": decision.id}
    try:
        container.replay.replay(snapshot, stored)
    except ReplayMismatch as exc:
        await container.sip.set_replay(decision.id, "mismatch")
        await container.notifier.send("error", f"replay mismatch {decision.id}")
        return {"status": "MISMATCH", "decision_id": decision.id, "actual": exc.actual, "expected": exc.expected}
    await container.sip.set_replay(decision.id, "match")
    return {"status": "MATCH", "decision_id": decision.id}


async def replay_all(container) -> dict:
    matched = 0
    mismatched = 0
    for decision in await container.sip.list_decisions():
        outcome = await replay_decision(container, decision.id)
        if outcome["status"] == "MATCH":
            matched += 1
        elif outcome["status"] == "MISMATCH":
            mismatched += 1
    return {"matched": matched, "mismatched": mismatched}
