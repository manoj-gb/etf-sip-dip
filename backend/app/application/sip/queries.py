"""Read models for the ledger and journal APIs."""

from __future__ import annotations

import csv
import io
from decimal import Decimal

from app.application.sip.books import balanced
from app.domain.ledger.holdings import holding_for
from app.domain.ledger.lots import Lot
from app.domain.ledger.xirr import xirr
from app.domain.money import paise_to_inr


def inr(paise: int) -> float:
    return float(paise_to_inr(paise))


def decision_view(row, orders: list, fills: list) -> dict:
    return {
        "id": row.id,
        "plan_id": row.plan_id,
        "trading_date": row.trading_date.isoformat(),
        "verdict": row.verdict,
        "reasons": row.reasons,
        "carry_before": {key: inr(value) for key, value in row.carry_before.items()},
        "carry_after": {key: inr(value) for key, value in row.carry_after.items()},
        "per_etf": [
            {
                "symbol": leg["symbol"],
                "ltp": None if leg["ltp_paise"] is None else inr(leg["ltp_paise"]),
                "reference": None if leg["reference_paise"] is None else inr(leg["reference_paise"]),
                "drop_pct": None if leg["drop_pct"] is None else float(leg["drop_pct"]),
                "premium_pct": None if leg["premium_pct"] is None else float(leg["premium_pct"]),
                "amount_inr": inr(leg["amount_paise"]),
                "units": leg["units"],
                "limit_price": None if leg["limit_price_paise"] is None else inr(leg["limit_price_paise"]),
            }
            for leg in row.per_etf
        ],
        "model_votes": row.model_votes,
        "config_version": row.config_version,
        "replay_status": row.replay_status,
        "orders": [order.id for order in orders],
        "fills": [fill.id for fill in fills],
    }


def plan_view(plan, month) -> dict:
    return {
        "id": plan.id,
        "name": plan.name,
        "status": plan.status,
        "monthly_budget_inr": inr(plan.monthly_budget_paise),
        "allocations": [
            {
                "symbol": item.symbol,
                "target_weight": float(item.target_weight),
                "min_weight": float(item.min_weight),
                "max_weight": float(item.max_weight),
            }
            for item in plan.allocations
        ],
        "pending_effective": None if plan.pending_effective is None else plan.pending_effective.isoformat(),
        "month": None
        if month is None
        else {
            "month": month.month,
            "budget_inr": inr(month.budget_paise),
            "deployed_inr": inr(month.deployed_paise),
            "trading_days": month.trading_days,
        },
    }


def holdings_view(lots: list, prices: dict[str, int], as_of) -> list[dict]:
    symbols = sorted({lot.symbol for lot in lots})
    domain_lots = [
        Lot(lot.id, lot.symbol, lot.open_qty, lot.remaining_qty, lot.cost_price_paise, lot.acquired) for lot in lots
    ]
    rows = []
    for symbol in symbols:
        price = prices.get(symbol, 0)
        view = holding_for(domain_lots, symbol, price)
        if view.qty == 0:
            continue
        flows: dict = {}
        for lot in lots:
            if lot.symbol != symbol or lot.remaining_qty <= 0:
                continue
            flows[lot.acquired] = flows.get(lot.acquired, 0) - lot.remaining_qty * lot.cost_price_paise
        rows.append(
            {
                "symbol": symbol,
                "qty": view.qty,
                "avg_cost": inr(view.avg_cost_paise),
                "invested_inr": inr(view.invested_paise),
                "market_value_inr": inr(view.market_value_paise),
                "unrealised_inr": inr(view.unrealised_paise),
                "xirr": _rate(flows, price, view.qty, as_of),
            }
        )
    return rows


def _rate(flows: dict, price: int, qty: int, as_of):
    if not flows or qty <= 0 or as_of <= min(flows):
        return None
    series = [(day, amount) for day, amount in sorted(flows.items())]
    series.append((as_of, qty * price))
    rate = xirr(series)
    if rate is None:
        return None
    return float(rate.quantize(Decimal("0.0001")))


def cash_view(rows: list, carry_paise: int) -> dict:
    return {
        "balanced": balanced(rows, carry_paise),
        "carry_inr": inr(carry_paise),
        "entries": [
            {
                "id": row.id,
                "ts": row.ts.isoformat(),
                "type": row.type,
                "symbol": row.symbol,
                "amount_inr": inr(row.amount_paise),
                "balance_after_inr": inr(row.balance_after_paise),
                "decision_id": row.decision_id,
            }
            for row in rows
        ],
    }


def csv_for(name: str, rows: list[dict]) -> str:
    if name not in {"orders", "fills", "lots", "cash", "charges"}:
        raise ValueError(name)
    buffer = io.StringIO()
    if not rows:
        return ""
    writer = csv.DictWriter(buffer, fieldnames=list(rows[0].keys()))
    writer.writeheader()
    writer.writerows(rows)
    return buffer.getvalue()
