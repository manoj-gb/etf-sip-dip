"""Walk-forward runs stay in memory and show up on the leaderboard."""

from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal

from app.domain.etf.stored import StoredBar


async def _login(client) -> None:
    response = await client.post("/api/v1/auth/login", json={"password": "test-password"})
    assert response.status_code == 200


def _bars() -> list[StoredBar]:
    start = date(2020, 1, 2)
    price = Decimal("200")
    rows = []
    for index in range(640):
        price += Decimal("-8") if index % 11 == 0 else Decimal("0.7")
        volume = 100 + (index % 7) * 50
        rows.append(
            StoredBar(
                "NIFTYBEES",
                start + timedelta(days=index),
                price,
                price,
                price,
                price,
                price,
                volume,
                price * volume,
                "nse_bhavcopy",
            )
        )
    return rows


async def test_walk_forward_leaderboard_is_repeatable(client, container) -> None:
    assert (await client.get("/api/v1/ml/leaderboard")).status_code == 401
    await _login(client)
    empty = await client.post("/api/v1/ml/runs", json={"models": ["hgb"], "kind": "walk_forward", "seed": 7})
    assert empty.status_code == 409
    refused = await client.post("/api/v1/ml/runs", json={"models": ["jev"], "kind": "walk_forward"})
    assert refused.status_code == 422
    unknown = await client.post("/api/v1/ml/runs", json={"models": ["nope"]})
    assert unknown.status_code == 422

    await container.universe.upsert_bars(_bars())
    first = await client.post(
        "/api/v1/ml/runs",
        json={"models": ["hgb", "baseline_always"], "kind": "walk_forward", "seed": 7},
    )
    assert first.status_code == 202
    second = await client.post(
        "/api/v1/ml/runs",
        json={"models": ["hgb", "baseline_always"], "kind": "walk_forward", "seed": 7},
    )
    assert second.status_code == 202
    by_model = {row["model"]: row for row in first.json()["runs"]}
    again = {row["model"]: row for row in second.json()["runs"]}
    assert by_model["hgb"]["accuracy"] is not None
    assert by_model["hgb"]["n"] > 0
    assert by_model["hgb"]["accuracy"] == again["hgb"]["accuracy"]
    assert by_model["hgb"]["f1"] == again["hgb"]["f1"]
    assert by_model["baseline_always"]["n"] > 0

    board = await client.get("/api/v1/ml/leaderboard", params={"scope": "walk_forward"})
    listed = {row["model"] for row in board.json()}
    assert listed == {"hgb", "baseline_always"}
    assert all(row["mode"] == "shadow" for row in board.json())
    live = await client.get("/api/v1/ml/leaderboard", params={"scope": "live_30d"})
    assert live.json() == []

    metrics = await client.get("/api/v1/ml/models/hgb/metrics")
    assert metrics.status_code == 200
    assert metrics.json()["confusion"]
    missing = await client.get("/api/v1/ml/models/missing/metrics")
    assert missing.status_code == 404

    runs = await client.get("/api/v1/ml/runs")
    assert len(runs.json()) == 4
    detail = await client.get(f"/api/v1/ml/runs/{runs.json()[0]['id']}")
    assert detail.status_code == 200
    assert detail.json()["folds"]
    assert (await client.get("/api/v1/ml/runs/999")).status_code == 404
