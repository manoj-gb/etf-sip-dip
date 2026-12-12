"""Postgres backtest store. Shapes match the in-memory repository."""

from __future__ import annotations

import json
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import text

from app.application.backtest.present import money


def _dump(value: object) -> str:
    return json.dumps(value, default=_json)


def _json(value: object):
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, datetime | date):
        return value.isoformat()
    raise TypeError(type(value).__name__)


def _load(value):
    if value is None or isinstance(value, dict | list):
        return value
    return json.loads(value)


class PgBacktestRepo:
    def __init__(self, session_factory) -> None:
        self._sf = session_factory

    async def create_run(self, *, name: str, snapshot: dict, window: dict, created_at: datetime) -> dict:
        async with self._sf() as session:
            run_id = (
                await session.execute(
                    text(
                        """
                        INSERT INTO backtest.backtest_runs (
                            created_at, name, status, config_snapshot, data_window, progress
                        ) VALUES (
                            :created_at, :name, 'queued', CAST(:snapshot AS jsonb), CAST(:window AS jsonb), 0
                        ) RETURNING id
                        """
                    ),
                    {
                        "created_at": created_at,
                        "name": name,
                        "snapshot": _dump(snapshot),
                        "window": _dump(window),
                    },
                )
            ).scalar_one()
            await session.commit()
        return await self.get_run(run_id)

    async def update_run(self, run_id: int, **fields: object) -> None:
        allowed = {"status", "progress", "error", "data_window"}
        sets = []
        params: dict[str, object] = {"id": run_id}
        for key, value in fields.items():
            if key not in allowed:
                continue
            if key == "data_window":
                sets.append("data_window = CAST(:data_window AS jsonb)")
                params["data_window"] = _dump(value)
            else:
                sets.append(f"{key} = :{key}")
                params[key] = value
        if not sets:
            return
        async with self._sf() as session:
            await session.execute(text(f"UPDATE backtest.backtest_runs SET {', '.join(sets)} WHERE id = :id"), params)
            await session.commit()

    async def finish_run(self, run_id: int, results: list, trades: list, attribution: list) -> None:
        async with self._sf() as session:
            for row in results:
                await session.execute(
                    text(
                        """
                        INSERT INTO backtest.backtest_results (
                            run_id, strategy, metrics, equity_curve, cashflows, per_etf
                        ) VALUES (
                            :run_id, :strategy, CAST(:metrics AS jsonb), CAST(:curve AS jsonb),
                            CAST(:flows AS jsonb), CAST(:per_etf AS jsonb)
                        )
                        """
                    ),
                    {
                        "run_id": run_id,
                        "strategy": row["strategy"],
                        "metrics": _dump(row["metrics"]),
                        "curve": _dump(row["equity_curve"]),
                        "flows": _dump(row["cashflows"]),
                        "per_etf": _dump(row["per_etf"]),
                    },
                )
            for trade in trades:
                await session.execute(
                    text(
                        """
                        INSERT INTO backtest.backtest_trades (
                            run_id, strategy, trading_date, symbol, qty,
                            price_paise, amount_paise, charges_paise, reason
                        ) VALUES (
                            :run_id, :strategy, :trading_date, :symbol, :qty, :price, :amount, :charges, :reason
                        )
                        """
                    ),
                    {
                        "run_id": run_id,
                        "strategy": trade["strategy"],
                        "trading_date": trade["date"],
                        "symbol": trade["symbol"],
                        "qty": trade["qty"],
                        "price": trade["price_paise"],
                        "amount": trade["amount_paise"],
                        "charges": trade["charges_paise"],
                        "reason": trade["reason"],
                    },
                )
            for step in attribution:
                await session.execute(
                    text(
                        """
                        INSERT INTO backtest.attribution_results (
                            run_id, step, xirr, increment, ci_low, ci_high
                        ) VALUES (
                            :run_id, :step, :xirr, :increment, :ci_low, :ci_high
                        )
                        """
                    ),
                    {"run_id": run_id, "step": step["step"], **step},
                )
            await session.execute(
                text("UPDATE backtest.backtest_runs SET status = 'done', progress = 1, error = NULL WHERE id = :id"),
                {"id": run_id},
            )
            await session.commit()

    async def get_run(self, run_id: int) -> dict | None:
        async with self._sf() as session:
            row = (
                (await session.execute(text("SELECT * FROM backtest.backtest_runs WHERE id = :id"), {"id": run_id}))
                .mappings()
                .first()
            )
            if row is None:
                return None
            results = (
                (
                    await session.execute(
                        text("SELECT * FROM backtest.backtest_results WHERE run_id = :id"),
                        {"id": run_id},
                    )
                )
                .mappings()
                .all()
            )
            trades = (
                (
                    await session.execute(
                        text("SELECT * FROM backtest.backtest_trades WHERE run_id = :id ORDER BY trading_date, symbol"),
                        {"id": run_id},
                    )
                )
                .mappings()
                .all()
            )
            steps = (
                (
                    await session.execute(
                        text("SELECT * FROM backtest.attribution_results WHERE run_id = :id"),
                        {"id": run_id},
                    )
                )
                .mappings()
                .all()
            )
        return {
            "id": row["id"],
            "created_at": row["created_at"],
            "name": row["name"],
            "status": row["status"],
            "config_snapshot": _load(row["config_snapshot"]),
            "data_window": _load(row["data_window"]),
            "progress": row["progress"],
            "error": row["error"],
            "results": [
                {
                    "strategy": item["strategy"],
                    "metrics": _load(item["metrics"]),
                    "equity_curve": _load(item["equity_curve"]),
                    "cashflows": _load(item["cashflows"]),
                    "per_etf": _load(item["per_etf"]),
                    "heatmap": (_load(item["metrics"]) or {}).get("heatmap", []),
                }
                for item in results
            ],
            "trades": [
                {
                    "strategy": item["strategy"],
                    "date": item["trading_date"].isoformat(),
                    "symbol": item["symbol"],
                    "qty": item["qty"],
                    "price_paise": item["price_paise"],
                    "amount_paise": item["amount_paise"],
                    "charges_paise": item["charges_paise"],
                    "reason": item["reason"],
                    "price_inr": money(item["price_paise"]),
                    "amount_inr": money(item["amount_paise"]),
                    "charges_inr": money(item["charges_paise"]),
                }
                for item in trades
            ],
            "attribution": [
                {
                    "step": item["step"],
                    "xirr": None if item["xirr"] is None else float(item["xirr"]),
                    "increment": None if item["increment"] is None else float(item["increment"]),
                    "ci_low": None if item["ci_low"] is None else float(item["ci_low"]),
                    "ci_high": None if item["ci_high"] is None else float(item["ci_high"]),
                }
                for item in steps
            ],
        }

    async def list_runs(self) -> list[dict]:
        async with self._sf() as session:
            ids = (await session.execute(text("SELECT id FROM backtest.backtest_runs ORDER BY id"))).scalars().all()
        return [await self.get_run(run_id) for run_id in ids]

    async def create_sweep(self, *, base: dict, grid: dict, split: dict, created_at: datetime) -> dict:
        async with self._sf() as session:
            sweep_id = (
                await session.execute(
                    text(
                        """
                        INSERT INTO backtest.sweeps (base_run_config, grid, split, status, created_at)
                        VALUES (
                            CAST(:base AS jsonb), CAST(:grid AS jsonb), CAST(:split AS jsonb), 'queued', :created_at
                        )
                        RETURNING id
                        """
                    ),
                    {"base": _dump(base), "grid": _dump(grid), "split": _dump(split), "created_at": created_at},
                )
            ).scalar_one()
            await session.commit()
        return await self.get_sweep(sweep_id)

    async def update_sweep_split(self, sweep_id: int, split: dict) -> None:
        current = await self.get_sweep(sweep_id)
        merged = {**(current["split"] if current else {}), **split}
        async with self._sf() as session:
            await session.execute(
                text("UPDATE backtest.sweeps SET split = CAST(:split AS jsonb) WHERE id = :id"),
                {"id": sweep_id, "split": _dump(merged)},
            )
            await session.commit()

    async def finish_sweep(self, sweep_id: int, cells: list, status: str = "done") -> None:
        async with self._sf() as session:
            await session.execute(text("DELETE FROM backtest.sweep_cells WHERE sweep_id = :id"), {"id": sweep_id})
            for cell in cells:
                await session.execute(
                    text(
                        """
                        INSERT INTO backtest.sweep_cells (
                            sweep_id, params, status, error, in_sample, out_of_sample, rank_in_sample, degradation
                        ) VALUES (
                            :sweep_id, CAST(:params AS jsonb), :status, :error, CAST(:in_sample AS jsonb),
                            CAST(:out_of_sample AS jsonb), :rank, :degradation
                        )
                        """
                    ),
                    {
                        "sweep_id": sweep_id,
                        "params": _dump(cell["params"]),
                        "status": cell["status"],
                        "error": cell["error"],
                        "in_sample": _dump(cell["in_sample"]),
                        "out_of_sample": _dump({**cell["out_of_sample"], "warning": cell.get("warning", False)}),
                        "rank": cell.get("rank_in_sample"),
                        "degradation": cell.get("degradation"),
                    },
                )
            await session.execute(
                text("UPDATE backtest.sweeps SET status = :status WHERE id = :id"),
                {"id": sweep_id, "status": status},
            )
            await session.commit()

    async def get_sweep(self, sweep_id: int) -> dict | None:
        async with self._sf() as session:
            row = (
                (await session.execute(text("SELECT * FROM backtest.sweeps WHERE id = :id"), {"id": sweep_id}))
                .mappings()
                .first()
            )
            if row is None:
                return None
            cells = (
                (
                    await session.execute(
                        text(
                            "SELECT * FROM backtest.sweep_cells WHERE sweep_id = :id ORDER BY rank_in_sample NULLS LAST"
                        ),
                        {"id": sweep_id},
                    )
                )
                .mappings()
                .all()
            )
        loaded_cells = []
        for cell in cells:
            out_of_sample = _load(cell["out_of_sample"]) or {}
            loaded_cells.append(
                {
                    "params": _load(cell["params"]),
                    "status": cell["status"],
                    "error": cell["error"],
                    "in_sample": _load(cell["in_sample"]),
                    "out_of_sample": out_of_sample,
                    "rank_in_sample": cell["rank_in_sample"],
                    "degradation": None if cell["degradation"] is None else float(cell["degradation"]),
                    "warning": bool(out_of_sample.get("warning")),
                }
            )
        return {
            "id": row["id"],
            "base_run_config": _load(row["base_run_config"]),
            "grid": _load(row["grid"]),
            "split": _load(row["split"]),
            "status": row["status"],
            "created_at": row["created_at"],
            "cells": loaded_cells,
        }

    async def save_projection(self, *, inputs: dict, outputs: dict, plan_id: int | None, created_at: datetime) -> dict:
        async with self._sf() as session:
            projection_id = (
                await session.execute(
                    text(
                        """
                        INSERT INTO backtest.projections (created_at, plan_id, inputs, outputs)
                        VALUES (:created_at, :plan_id, CAST(:inputs AS jsonb), CAST(:outputs AS jsonb))
                        RETURNING id
                        """
                    ),
                    {
                        "created_at": created_at,
                        "plan_id": plan_id,
                        "inputs": _dump(inputs),
                        "outputs": _dump(outputs),
                    },
                )
            ).scalar_one()
            await session.commit()
        return {"id": projection_id, "created_at": created_at, "plan_id": plan_id, "inputs": inputs, "outputs": outputs}
