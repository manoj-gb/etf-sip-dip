"""Identifiers that must stay stable across retries."""

from __future__ import annotations

from uuid import UUID, uuid4


def new_correlation_id() -> UUID:
    return uuid4()


def client_order_id(decision_id: str, symbol: str, attempt: int) -> str:
    return f"{decision_id}:{symbol}:{attempt}"
