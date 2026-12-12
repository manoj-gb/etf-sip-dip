"""Turn stored walk-forward predictions into same-day gating votes.

A prediction is usable only on its own as_of date. The outcome label is not read.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from app.domain.sip.state import Vote


def votes_for_day(day: date, rows: list[dict], model: str) -> tuple[Vote, ...]:
    votes: list[Vote] = []
    for row in rows:
        if row.get("model") != model or row.get("p_up") is None:
            continue
        as_of = row.get("as_of")
        if isinstance(as_of, str):
            as_of = date.fromisoformat(as_of)
        if as_of != day:
            continue
        votes.append(Vote(model, "gating", Decimal(str(row["p_up"]))))
    return tuple(votes)
