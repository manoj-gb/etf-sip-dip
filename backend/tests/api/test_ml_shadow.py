"""A decision day records shadow predictions and still places the paper order."""

from datetime import date
from decimal import Decimal

from app.adapters.data.fake import FakeMarketData
from app.application.calendar_service import TradingCalendar
from app.application.etf.ingest import IngestBatch, apply_batch
from app.application.sip.evaluate_day_job import evaluate_plan
from app.application.sip.jobs import decide_all
from app.domain.etf.models import EtfListing
from app.domain.etf.stored import StoredBar
from app.domain.ml.ports import Prediction
from app.domain.ports import Quote

_SHADOW = {"baseline_always", "baseline_dip", "logreg", "hgb", "xgb", "lgbm", "ensemble", "jev"}


async def _login(client) -> None:
    response = await client.post("/api/v1/auth/login", json={"password": "test-password"})
    assert response.status_code == 200


async def _ready(container) -> None:
    listing = EtfListing(
        "SMALLCAP", "INF000000001", "Small ETF", date(2020, 1, 8), "Nifty Smallcap 250", "EQUITY", "nse_etf_list"
    )
    await apply_batch(container.universe, IngestBatch([listing], [], [], [], [], []))
    await container.universe.upsert_bars(
        [
            StoredBar(
                "SMALLCAP",
                date(2026, 11, 9),
                Decimal("100"),
                Decimal("100"),
                Decimal("100"),
                Decimal("100"),
                Decimal("100"),
                10,
                Decimal("1000"),
                "nse_bhavcopy",
            )
        ]
    )
    container.market = FakeMarketData({"SMALLCAP": Quote("SMALLCAP", 9900, container.clock.now_utc())})
    container.calendar._cache.set("calendar:0", TradingCalendar(set(), set()))


async def _plan(client) -> int:
    created = await client.post(
        "/api/v1/plans",
        json={"name": "Dip", "monthly_budget_inr": 40000, "allocations": [{"symbol": "SMALLCAP", "target_weight": 1}]},
    )
    assert created.status_code == 200
    plan_id = created.json()["id"]
    assert (await client.post(f"/api/v1/plans/{plan_id}/activate")).status_code == 200
    return plan_id


async def test_shadow_predictions_do_not_change_the_buy(client, container) -> None:
    await _login(client)
    await _ready(container)
    await _plan(client)

    first = await decide_all(container)
    second = await decide_all(container)
    assert first[0].verdict == "BUY"
    assert first[0].id == second[0].id

    listed = await client.get("/api/v1/ml/predictions")
    assert listed.status_code == 200
    rows = listed.json()
    assert {row["model"] for row in rows} == _SHADOW
    assert {row["symbol"] for row in rows} == {"SMALLCAP"}
    assert {row["as_of"] for row in rows} == {"2026-11-10"}
    assert all(row["label"] == "abstain" for row in rows)
    assert all(row["decision_id"] == first[0].id for row in rows)
    jev = next(row for row in rows if row["model"] == "jev")
    assert jev["label"] == "abstain"
    assert jev["meta"]["reason"] == "no_bar"

    again = await client.get("/api/v1/ml/predictions")
    assert len(again.json()) == len(rows)

    holdings = await client.get("/api/v1/holdings")
    assert holdings.json()[0]["qty"] > 0


async def test_a_prediction_failure_still_buys(client, container, monkeypatch) -> None:
    await _login(client)
    await _ready(container)
    await _plan(client)

    called = {"n": 0}

    async def boom(*_args, **_kwargs):
        called["n"] += 1
        raise RuntimeError("model down")

    monkeypatch.setattr("app.application.sip.evaluate_day_job.predict_for_decision", boom)
    made = await decide_all(container)
    assert called["n"] == 1
    assert made[0].verdict == "BUY"
    assert (await client.get("/api/v1/holdings")).json()[0]["qty"] > 0


def _low_vote(mode: str):
    async def forecast(*_args, **_kwargs):
        return [
            {
                "model": "hgb",
                "mode": mode,
                "symbol": "SMALLCAP",
                "decision_id": None,
                "as_of": "2026-11-10",
                "horizon_days": 5,
                "p_up": 0.1,
                "label": "down",
                "confidence": 0.1,
                "features": {},
                "meta": {},
                "created_at": "2026-11-10T09:00:00+00:00",
            }
        ]

    return forecast


async def test_a_shadow_vote_does_not_block_the_buy(client, container, monkeypatch) -> None:
    await _login(client)
    await _ready(container)
    await _plan(client)
    monkeypatch.setattr("app.application.sip.evaluate_day_job.predict_for_decision", _low_vote("shadow"))
    made = await decide_all(container)
    assert made[0].verdict == "BUY"


async def test_a_preview_uses_gating_votes_and_stores_nothing(client, container, monkeypatch) -> None:
    await _login(client)
    await _ready(container)
    plan_id = await _plan(client)
    monkeypatch.setattr("app.application.sip.evaluate_day_job.predict_for_decision", _low_vote("gating"))

    decision = await evaluate_plan(container, plan_id, persist=False)

    assert decision is not None
    assert decision.verdict == "BLOCKED"
    assert decision.model_votes[0]["mode"] == "gating"
    assert await container.sip.decision_on(plan_id, date(2026, 11, 10)) is None
    assert container.ml.list_predictions() == []


async def test_preview_does_not_spend_the_jev_budget(client, container, monkeypatch) -> None:
    await _login(client)
    await _ready(container)
    plan_id = await _plan(client)
    await container.config.save({"ml": {"mode_per_model": {"jev": "gating"}}}, actor="test", reason="gate jev")
    spent = {"n": 0}

    class SpendingJev:
        def __init__(self) -> None:
            self.quotes = 0

        async def quote(self, _features: dict) -> Prediction:
            self.quotes += 1
            return Prediction(0.1, "down", 0.9, False, {"accounted": False, "input_tokens": 0, "cost_inr": "0"})

        async def predict(self, _features: dict) -> Prediction:
            spent["n"] += 1
            container.ml.add_jev_call(container.clock.today_ist().isoformat())
            await container.notifier.send("error", "Jev request failed")
            return Prediction(0.1, "down", 0.9, False, {})

    jev = SpendingJev()
    container.jev = jev

    async def ready(*_args, **_kwargs):
        return {"complete": True, "rsi_14": 40.0}, None

    monkeypatch.setattr("app.application.ml.predict_day._features", ready)

    preview = await evaluate_plan(container, plan_id, persist=False)
    assert preview is not None
    assert preview.verdict == "BLOCKED"
    assert jev.quotes == 1
    assert spent["n"] == 0
    assert container.ml.jev_usage("2026-11-10")["calls"] == 0
    assert container.ml.jev_usage("2026-11-10")["failures"] == 0
    assert container.ml.list_predictions() == []

    saved = await evaluate_plan(container, plan_id, persist=True)
    assert saved is not None
    assert saved.verdict == "BLOCKED"
    assert spent["n"] == 0
    assert jev.quotes == 1
    assert container.ml.jev_usage("2026-11-10")["calls"] == 1

    again = await evaluate_plan(container, plan_id, persist=False)
    assert again is not None
    assert again.verdict == "BLOCKED"
    assert jev.quotes == 1
    assert spent["n"] == 0
    assert container.ml.jev_usage("2026-11-10")["calls"] == 1


async def test_a_stored_jev_abstain_does_not_skip_the_live_call(client, container, monkeypatch) -> None:
    await _login(client)
    await _ready(container)
    plan_id = await _plan(client)
    container.ml.save_prediction(
        {
            "model": "jev",
            "mode": "shadow",
            "symbol": "SMALLCAP",
            "decision_id": None,
            "as_of": "2026-11-10",
            "horizon_days": 5,
            "p_up": None,
            "label": "abstain",
            "confidence": None,
            "features": {},
            "meta": {"reason": "no_bar"},
            "created_at": "2026-11-10T09:00:00+00:00",
        }
    )
    called = {"n": 0}

    class LaterJev:
        async def quote(self, _features: dict) -> Prediction:
            raise AssertionError("preview")

        async def predict(self, _features: dict) -> Prediction:
            called["n"] += 1
            return Prediction(0.8, "up", 0.8, False, {})

    container.jev = LaterJev()

    async def ready(*_args, **_kwargs):
        return {"complete": True, "rsi_14": 40.0}, None

    monkeypatch.setattr("app.application.ml.predict_day._features", ready)
    saved = await evaluate_plan(container, plan_id, persist=True)
    assert saved is not None
    assert called["n"] == 1
    assert saved.verdict == "BUY"


async def test_a_gating_vote_blocks_the_buy(client, container, monkeypatch) -> None:
    await _login(client)
    await _ready(container)
    await _plan(client)
    monkeypatch.setattr("app.application.sip.evaluate_day_job.predict_for_decision", _low_vote("gating"))
    made = await decide_all(container)
    assert made[0].verdict == "BLOCKED"
    assert made[0].model_votes[0]["mode"] == "gating"
    holdings = await client.get("/api/v1/holdings")
    assert holdings.json() == []


async def test_force_deploy_buys_despite_a_gating_vote(client, container, monkeypatch) -> None:
    await _login(client)
    await _ready(container)
    plan_id = await _plan(client)
    monkeypatch.setattr("app.application.sip.evaluate_day_job.predict_for_decision", _low_vote("gating"))
    decision = await evaluate_plan(container, plan_id, persist=True, force=True)
    assert decision is not None
    assert decision.verdict == "FORCED_BUY"
