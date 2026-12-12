"""JSON shapes for backtest and projection responses. Rates are floats at the boundary."""

from __future__ import annotations

from datetime import date
from decimal import ROUND_HALF_UP, Decimal

from app.domain.backtest.metrics import (
    average_cost,
    average_price,
    cagr,
    daily_returns,
    idle_cash_pct,
    max_drawdown,
    month_returns,
    portfolio_xirr,
    sharpe,
    sortino,
    total_return,
    volatility,
    worst_month,
)
from app.domain.backtest.simulator import PathResult
from app.domain.money import paise_to_inr

PAST_PERFORMANCE = "Past performance does not imply future returns."
TAX_LIMITS = (
    "The after-tax figure excludes surcharge and assumes the LTCG exemption is otherwise unused."
)


def money(paise: int) -> float:
    return float(paise_to_inr(paise))


def num(value: Decimal | None) -> float | None:
    if value is None:
        return None
    return float(value)


def _inr_from_paise_decimal(value: Decimal | None) -> float | None:
    if value is None:
        return None
    paise = int(value.to_integral_value(rounding=ROUND_HALF_UP))
    return money(paise)


def summarise(path: PathResult, closes: list[int]) -> dict:
    values = [point[1] for point in path.equity_paise]
    invested = path.invested_paise[-1] if path.invested_paise else 0
    final = values[-1] if values else 0
    span = Decimal(0)
    if len(path.equity_paise) >= 2:
        span = Decimal((path.equity_paise[-1][0] - path.equity_paise[0][0]).days) / Decimal(365)
    returns = daily_returns(values)
    buys = [(trade.qty, trade.price_paise) for trade in path.trades]
    return {
        "xirr": num(portfolio_xirr(list(path.cashflows))),
        "cagr": num(cagr(final, invested, span)),
        "total_return": num(total_return(final, invested)),
        "volatility": num(volatility(returns)),
        "max_drawdown": num(max_drawdown(values)),
        "sharpe": num(sharpe(returns)),
        "sortino": num(sortino(returns)),
        "avg_cost_inr": _inr_from_paise_decimal(average_cost(buys)),
        "avg_price_inr": _inr_from_paise_decimal(average_price(closes)),
        "idle_cash_pct": num(idle_cash_pct(list(path.carry_paise), list(path.invested_paise))),
        "charges_inr": money(path.charges_paise),
        "buy_days": path.buy_days,
        "worst_month": num(worst_month(month_returns(list(path.equity_paise)))),
        "total_invested_inr": money(invested),
        "final_value_inr": money(final),
    }


def curve(path: PathResult) -> list[dict]:
    return [{"date": day.isoformat(), "value_inr": money(value)} for day, value in path.equity_paise]


def per_etf(path: PathResult) -> dict:
    rows: dict[str, dict] = {}
    for trade in path.trades:
        row = rows.setdefault(trade.symbol, {"qty": 0, "amount_paise": 0, "charges_paise": 0})
        row["qty"] += trade.qty
        row["amount_paise"] += trade.amount_paise
        row["charges_paise"] += trade.charges_paise
    view = {}
    for symbol, row in rows.items():
        cost = None if row["qty"] <= 0 else Decimal(row["amount_paise"]) / Decimal(row["qty"])
        view[symbol] = {
            "qty": row["qty"],
            "amount_inr": money(row["amount_paise"]),
            "charges_inr": money(row["charges_paise"]),
            "avg_cost_inr": _inr_from_paise_decimal(cost),
        }
    return view


def heatmap(days: list[date], path: PathResult) -> list[dict]:
    if path.verdicts:
        return [
            {"date": day.isoformat(), "buy": verdict in {"BUY", "FORCED_BUY"}}
            for day, verdict in zip(days, path.verdicts, strict=False)
        ]
    bought = {trade.day for trade in path.trades}
    return [{"date": day.isoformat(), "buy": day in bought} for day in days]


def trade_view(trade) -> dict:
    return {
        "date": trade.day.isoformat() if hasattr(trade, "day") else trade["date"],
        "symbol": trade.symbol if hasattr(trade, "symbol") else trade["symbol"],
        "qty": trade.qty if hasattr(trade, "qty") else trade["qty"],
        "price_inr": money(trade.price_paise) if hasattr(trade, "price_paise") else trade["price_inr"],
        "amount_inr": money(trade.amount_paise) if hasattr(trade, "amount_paise") else trade["amount_inr"],
        "charges_inr": money(trade.charges_paise) if hasattr(trade, "charges_paise") else trade["charges_inr"],
        "reason": trade.reason if hasattr(trade, "reason") else trade["reason"],
    }


def stored_trade(strategy: str, trade) -> dict:
    return {
        "strategy": strategy,
        "date": trade.day.isoformat(),
        "symbol": trade.symbol,
        "qty": trade.qty,
        "price_paise": trade.price_paise,
        "amount_paise": trade.amount_paise,
        "charges_paise": trade.charges_paise,
        "reason": trade.reason,
        "price_inr": money(trade.price_paise),
        "amount_inr": money(trade.amount_paise),
        "charges_inr": money(trade.charges_paise),
    }
