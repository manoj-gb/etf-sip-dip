"""In-memory backtest store. Postgres is used when STORAGE=postgres."""

from __future__ import annotations

import copy
from datetime import datetime
from decimal import Decimal


class MemoryBacktestRepo:
    def __init__(self) -> None:
        self.runs: dict[int, dict] = {}
        self.sweeps: dict[int, dict] = {}
        self.projections: dict[int, dict] = {}

    async def create_run(self, *, name: str, snapshot: dict, window: dict, created_at: datetime) -> dict:
        run_id = len(self.runs) + 1
        self.runs[run_id] = {
            "id": run_id,
            "created_at": created_at,
            "name": name,
            "status": "queued",
            "config_snapshot": snapshot,
            "data_window": window,
            "progress": Decimal(0),
            "error": None,
            "results": [],
            "trades": [],
            "attribution": [],
        }
        return copy.deepcopy(self.runs[run_id])

    async def update_run(self, run_id: int, **fields: object) -> None:
        self.runs[run_id].update(fields)

    async def finish_run(self, run_id: int, results: list, trades: list, attribution: list) -> None:
        row = self.runs[run_id]
        row["results"] = results
        row["trades"] = trades
        row["attribution"] = attribution
        row["status"] = "done"
        row["progress"] = Decimal(1)
        row["error"] = None

    async def get_run(self, run_id: int) -> dict | None:
        row = self.runs.get(run_id)
        return None if row is None else copy.deepcopy(row)

    async def list_runs(self) -> list[dict]:
        return [copy.deepcopy(self.runs[key]) for key in sorted(self.runs)]

    async def create_sweep(self, *, base: dict, grid: dict, split: dict, created_at: datetime) -> dict:
        sweep_id = len(self.sweeps) + 1
        self.sweeps[sweep_id] = {
            "id": sweep_id,
            "base_run_config": base,
            "grid": grid,
            "split": split,
            "status": "queued",
            "created_at": created_at,
            "cells": [],
        }
        return copy.deepcopy(self.sweeps[sweep_id])

    async def update_sweep_split(self, sweep_id: int, split: dict) -> None:
        self.sweeps[sweep_id]["split"].update(split)

    async def finish_sweep(self, sweep_id: int, cells: list, status: str = "done") -> None:
        self.sweeps[sweep_id]["cells"] = cells
        self.sweeps[sweep_id]["status"] = status

    async def get_sweep(self, sweep_id: int) -> dict | None:
        row = self.sweeps.get(sweep_id)
        return None if row is None else copy.deepcopy(row)

    async def save_projection(self, *, inputs: dict, outputs: dict, plan_id: int | None, created_at: datetime) -> dict:
        projection_id = len(self.projections) + 1
        self.projections[projection_id] = {
            "id": projection_id,
            "created_at": created_at,
            "plan_id": plan_id,
            "inputs": inputs,
            "outputs": outputs,
        }
        return copy.deepcopy(self.projections[projection_id])
