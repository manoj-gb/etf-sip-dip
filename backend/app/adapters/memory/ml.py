"""In-process model runs. The ml tables are ready for a database repository later."""

from __future__ import annotations

from decimal import Decimal


class MemoryMlRepo:
    def __init__(self) -> None:
        self.runs: list[dict] = []
        self.metrics: dict[tuple[str, str], dict] = {}
        self.history: list[dict] = []
        self.predictions: list[dict] = []
        self.outcomes: dict[int, dict] = {}
        self.promotions: list[dict] = []
        self.drift: list[dict] = []
        self.jev: dict[str, dict] = {}
        self.quotes: dict[tuple[str, str, int], dict] = {}

    def save_run(self, row: dict) -> dict:
        stored = {**row, "id": len(self.runs) + 1}
        self.runs.append(stored)
        return stored

    def save_metrics(self, row: dict) -> None:
        self.history.append(dict(row))
        self.metrics[(row["model"], row["scope"])] = row

    def leaderboard(self, scope: str) -> list[dict]:
        rows = [row for row in self.metrics.values() if row["scope"] == scope]
        return sorted(rows, key=lambda row: row["model"])

    def metrics_for(self, key: str, scope: str) -> dict | None:
        return self.metrics.get((key, scope))

    def metric_history(self, key: str, scope: str) -> list[dict]:
        return [row for row in self.history if row.get("model") == key and row.get("scope") == scope]

    def get_run(self, run_id: int) -> dict | None:
        for row in self.runs:
            if row["id"] == run_id:
                return row
        return None

    def latest_artifact(self, model: str) -> str | None:
        for row in reversed(self.runs):
            if row["model"] == model and row.get("kind") == "train" and row.get("artifact_path"):
                return row["artifact_path"]
        return None

    def save_prediction(self, row: dict) -> dict:
        for index, existing in enumerate(self.predictions):
            if (
                existing["model"] == row["model"]
                and existing["symbol"] == row["symbol"]
                and existing["as_of"] == row["as_of"]
                and existing["horizon_days"] == row["horizon_days"]
            ):
                if existing.get("p_up") is None and row.get("p_up") is not None:
                    stored = {**row, "id": existing["id"]}
                    self.predictions[index] = stored
                    return stored
                return existing
        stored = {**row, "id": len(self.predictions) + 1}
        self.predictions.append(stored)
        return stored

    def save_outcome(self, prediction_id: int, row: dict) -> dict:
        existing = self.outcomes.get(prediction_id)
        if existing is not None:
            return existing
        self.outcomes[prediction_id] = row
        return row

    def unresolved(self) -> list[dict]:
        return [row for row in self.predictions if row["id"] not in self.outcomes]

    def prediction(self, prediction_id: int) -> dict | None:
        for item in self.predictions:
            if item["id"] == prediction_id:
                return {**item, "outcome": self.outcomes.get(item["id"])}
        return None

    def save_drift(self, flags: list[dict], computed_on: str) -> dict:
        stored = {"computed_on": computed_on, "flags": flags}
        self.drift.append(stored)
        return stored

    def latest_drift(self) -> dict | None:
        return self.drift[-1] if self.drift else None

    def list_predictions(
        self,
        model: str | None = None,
        symbol: str | None = None,
        resolved: bool | None = None,
    ) -> list[dict]:
        rows = []
        for item in self.predictions:
            if model is not None and item["model"] != model:
                continue
            if symbol is not None and item["symbol"] != symbol:
                continue
            outcome = self.outcomes.get(item["id"])
            if resolved is True and outcome is None:
                continue
            if resolved is False and outcome is not None:
                continue
            rows.append({**item, "outcome": outcome})
        return rows

    def add_promotion(self, row: dict) -> dict:
        stored = {**row, "id": len(self.promotions) + 1}
        self.promotions.append(stored)
        return stored

    def remember_jev_quote(self, symbol: str, as_of: str, horizon: int, row: dict) -> None:
        if row.get("p_up") is None:
            return
        self.quotes[(symbol, as_of, int(horizon))] = dict(row)

    def jev_quote(self, symbol: str, as_of: str, horizon: int) -> dict | None:
        return self.quotes.get((symbol, as_of, int(horizon)))

    def jev_usage(self, day: str) -> dict:
        return self.jev.setdefault(
            day,
            {"date": day, "calls": 0, "failures": 0, "input_tokens": 0, "cost_inr": "0", "versions": []},
        )

    def add_jev_call(self, day: str) -> None:
        self.jev_usage(day)["calls"] += 1

    def add_jev_failure(self, day: str) -> None:
        self.jev_usage(day)["failures"] += 1

    def add_jev_tokens(self, day: str, tokens: int, version: str, cost: str) -> None:
        row = self.jev_usage(day)
        row["input_tokens"] += tokens
        row["cost_inr"] = str(Decimal(row["cost_inr"]) + Decimal(cost))
        if version and version not in row["versions"]:
            row["versions"].append(version)
