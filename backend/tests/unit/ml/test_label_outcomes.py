"""Outcomes are labelled once the horizon has passed, then live metrics move."""

from datetime import UTC, date, datetime, timedelta
from decimal import Decimal

from app.application.ml.jobs import run_scheduled
from app.domain.etf.stored import StoredBar


def _bar(symbol: str, trading_date: date, close: str) -> StoredBar:
    price = Decimal(close)
    return StoredBar(symbol, trading_date, price, price, price, price, price, 100, price * 100, "nse_bhavcopy")


def _prediction(model: str, as_of: str, label: str, p_up: float | None) -> dict:
    return {
        "model": model,
        "mode": "shadow",
        "symbol": "SMALLCAP",
        "decision_id": None,
        "as_of": as_of,
        "horizon_days": 5,
        "p_up": p_up,
        "label": label,
        "confidence": p_up,
        "features": {},
        "meta": {},
    }


async def test_horizon_labels_and_rolling_windows(client, container) -> None:
    start = date(2026, 8, 1)
    replacements = {date(2026, 8, 6): "110", date(2026, 9, 6): "110", date(2026, 11, 6): "90"}
    bars = []
    for offset in range((date(2026, 11, 10) - start).days + 1):
        trading_date = start + timedelta(days=offset)
        bars.append(_bar("SMALLCAP", trading_date, replacements.get(trading_date, "100")))
    await container.universe.upsert_bars(bars)
    container.ml.save_prediction(_prediction("baseline_always", "2026-08-01", "up", 0.8))
    container.ml.save_prediction(_prediction("baseline_always", "2026-09-01", "up", 0.7))
    container.ml.save_prediction(_prediction("baseline_always", "2026-11-01", "down", 0.2))
    container.ml.save_prediction(_prediction("baseline_dip", "2026-11-01", "abstain", None))
    container.ml.save_prediction(_prediction("baseline_always", "2026-11-08", "up", 0.6))

    labelled = await run_scheduled(container, "outcome_labelling")
    assert labelled == 4
    assert await run_scheduled(container, "outcome_labelling") == 0

    by_date = {
        row["as_of"]: row
        for row in container.ml.list_predictions()
        if row["model"] == "baseline_always" and row["label"] != "abstain"
    }
    assert by_date["2026-08-01"]["outcome"]["actual_up"] is True
    assert by_date["2026-08-01"]["outcome"]["correct"] is True
    assert by_date["2026-08-01"]["outcome"]["buy_price_paise"] == 10000
    assert by_date["2026-08-01"]["outcome"]["end_price_paise"] == 11000
    assert by_date["2026-11-01"]["outcome"]["actual_up"] is False
    assert by_date["2026-11-01"]["outcome"]["correct"] is True
    abstain = [row for row in container.ml.list_predictions() if row["model"] == "baseline_dip"][0]
    assert abstain["outcome"]["correct"] is None
    pending = [
        row
        for row in container.ml.list_predictions()
        if row["model"] == "baseline_always" and row["as_of"] == "2026-11-08"
    ][0]
    assert pending["outcome"] is None

    assert container.ml.leaderboard("live_30d")[0]["n"] == 1
    assert container.ml.leaderboard("live_90d")[0]["n"] == 2
    assert container.ml.leaderboard("live_all")[0]["n"] == 3
    history = container.ml.metric_history("baseline_always", "live_30d")
    assert history[0]["computed_on"] == "2026-11-10"
    assert history[0]["f1"] == container.ml.leaderboard("live_30d")[0]["f1"]

    logged_in = await client.post("/api/v1/auth/login", json={"password": "test-password"})
    assert logged_in.status_code == 200
    series = await client.get(
        "/api/v1/ml/models/baseline_always/metrics/history",
        params={"metric": "f1", "scope": "live_30d"},
    )
    assert series.status_code == 200
    assert series.json()[0]["computed_on"] == "2026-11-10"
    assert series.json()[0]["value"] == history[0]["f1"]
    listed = await client.get("/api/v1/ml/predictions", params={"model": "baseline_always", "resolved": True})
    assert listed.status_code == 200
    assert len(listed.json()) == 3
    unknown = await client.get(
        "/api/v1/ml/models/baseline_always/metrics/history",
        params={"metric": "nope"},
    )
    assert unknown.status_code == 422


async def test_a_flat_call_is_wrong_when_the_price_falls(container) -> None:
    await container.universe.upsert_bars(_span())
    container.ml.save_prediction(_prediction("jev", "2026-11-01", "flat", 0.2))

    assert await run_scheduled(container, "outcome_labelling") == 1

    resolved = container.ml.list_predictions(model="jev")[0]
    assert resolved["outcome"]["actual_up"] is False
    assert resolved["outcome"]["correct"] is False
    published = container.ml.leaderboard("live_all")
    assert published[0]["model"] == "jev"
    assert published[0]["n"] == 0


async def test_a_quiet_day_drops_rows_that_aged_out_of_the_window(container, clock) -> None:
    await container.universe.upsert_bars(_span())
    container.ml.save_prediction(_prediction("baseline_always", "2026-11-01", "down", 0.2))

    assert await run_scheduled(container, "outcome_labelling") == 1
    assert container.ml.leaderboard("live_30d")[0]["n"] == 1

    clock.set(datetime(2026, 12, 20, 9, 0, tzinfo=UTC))
    assert await run_scheduled(container, "outcome_labelling") == 0
    assert container.ml.leaderboard("live_30d")[0]["n"] == 0
    assert container.ml.leaderboard("live_all")[0]["n"] == 1


async def test_live_metrics_use_the_current_mode(container) -> None:
    await container.universe.upsert_bars(_span())
    container.ml.save_prediction(_prediction("baseline_always", "2026-11-01", "down", 0.2))
    await container.config.save(
        {"ml": {"mode_per_model": {"baseline_always": "gating"}}},
        actor="test",
        reason="promote",
    )

    assert await run_scheduled(container, "outcome_labelling") == 1

    assert container.ml.leaderboard("live_all")[0]["mode"] == "gating"


def _span() -> list[StoredBar]:
    start = date(2026, 11, 1)
    bars = []
    for offset in range(10):
        trading_date = start + timedelta(days=offset)
        close = "90" if trading_date == date(2026, 11, 6) else "100"
        bars.append(_bar("SMALLCAP", trading_date, close))
    return bars
