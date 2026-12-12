"""Projection figures and a stored backtest run."""

from datetime import date
from decimal import Decimal

from app.domain.etf.stored import StoredBar, StoredIndexPoint


async def _login(client) -> None:
    response = await client.post("/api/v1/auth/login", json={"password": "test-password"})
    assert response.status_code == 200


def _bar(symbol: str, day: date, close: str) -> StoredBar:
    price = Decimal(close)
    return StoredBar(symbol, day, price, price, price, price, price, 1000, price * 1000, "test")


async def test_projection_matches_the_research_fixture(client) -> None:
    blocked = await client.post(
        "/api/v1/projections",
        json={"monthly_inr": 20000, "years": 10, "cagr_scenarios": [0.12]},
    )
    assert blocked.status_code == 401
    await _login(client)
    response = await client.post(
        "/api/v1/projections",
        json={
            "monthly_inr": 20000,
            "years": 10,
            "cagr_scenarios": [0.12, 0.18, 0.25, 0.40],
            "target_corpus_inr": 30000000,
        },
    )
    assert response.status_code == 200, response.text
    body = response.json()
    by_cagr = {round(row["cagr"], 2): row for row in body["scenarios"]}
    assert abs(by_cagr[0.12]["corpus_inr"] - 4438601) <= 1
    assert abs(by_cagr[0.12]["after_tax"]["corpus_inr"] - 4188637) <= 1
    assert abs(body["required_cagr_for_target"] - 0.4815) < 0.0002
    assert "surcharge" in body["disclaimer"]


async def test_backtest_stores_a_run_and_exports_json(client, container) -> None:
    await _login(client)
    days = [date(2024, 1, day) for day in (2, 3, 4, 5, 8, 9)]
    closes = ["100", "101", "99", "98", "102", "97"]
    bars = [_bar("AAA", day, close) for day, close in zip(days, closes, strict=True)]
    bars += [_bar("BBB", day, close) for day, close in zip(days, closes, strict=True)]
    await container.universe.upsert_bars(bars)
    points = [
        StoredIndexPoint("nifty50", day, Decimal(close), None, "test") for day, close in zip(days, closes, strict=True)
    ]
    await container.universe.upsert_index(points)
    started = await client.post(
        "/api/v1/backtests",
        json={
            "etfs": [{"symbol": "AAA", "weight": 0.5}, {"symbol": "BBB", "weight": 0.5}],
            "date_from": "2024-01-02",
            "date_to": "2024-01-09",
            "monthly_budget_inr": 10000,
            "name": "sample",
        },
    )
    assert started.status_code == 202, started.text
    run_id = started.json()["id"]
    fetched = await client.get(f"/api/v1/backtests/{run_id}")
    assert fetched.status_code == 200
    body = fetched.json()
    assert body["status"] == "done"
    assert body["config_snapshot"]["cost_schedule"]["broker"] == "dhan"
    assert body["config_snapshot"]["seed"] == 42
    assert body["data_window"]["data_hash"]
    assert body["data_window"]["decision_price_proxy"] == "close_of_day"
    assert body["data_window"]["intraday_fallback"] is False
    names = {row["strategy"] for row in body["results"]}
    assert "dip_sip" in names and "daily_sip" in names
    assert "proxy" in body["disclaimer"]
    events = [event.event_type for event in container.audit._repo.rows]
    assert "backtest.created" in events and "backtest.completed" in events

    sweep = await client.post(
        "/api/v1/sweeps",
        json={
            "etfs": [{"symbol": "AAA", "weight": 1}],
            "date_from": "2024-01-02",
            "date_to": "2024-01-09",
            "monthly_budget_inr": 10000,
            "grid": {"min_drop_pct": [0, 1]},
            "train_fraction": 0.7,
        },
    )
    assert sweep.status_code == 202, sweep.text
    detail = await client.get(f"/api/v1/sweeps/{sweep.json()['id']}")
    assert detail.status_code == 200
    assert len(detail.json()["cells"]) == 2
    assert detail.json()["best"]["rank_in_sample"] == 1

    container.ml.save_prediction(
        {
            "model": "logreg",
            "symbol": "AAA",
            "as_of": "2024-01-04",
            "horizon_days": 5,
            "p_up": "0.10",
            "label": "up",
        }
    )
    container.ml.save_prediction(
        {
            "model": "logreg",
            "symbol": "AAA",
            "as_of": "2024-01-09",
            "horizon_days": 5,
            "p_up": "0.01",
        }
    )
    gated = await client.post(
        "/api/v1/backtests",
        json={
            "etfs": [{"symbol": "AAA", "weight": 1}],
            "date_from": "2024-01-02",
            "date_to": "2024-01-09",
            "monthly_budget_inr": 10000,
            "include_ml_gating_model": "logreg",
        },
    )
    assert gated.status_code == 202, gated.text
    gated_body = (await client.get(f"/api/v1/backtests/{gated.json()['id']}")).json()
    by_strategy = {row["strategy"]: row for row in gated_body["results"]}
    assert "ml_gated" in by_strategy
    assert by_strategy["ml_gated"]["metrics"]["buy_days"] < by_strategy["dip_sip"]["metrics"]["buy_days"]

    history = await client.get("/api/v1/projections/history-check?symbols=AAA")
    assert history.status_code == 200
    assert history.json()["truncated"] is True
    assert history.json()["window_years"] == 10
