"""Plan, decision, replay, and the cash invariant over the in-memory ledger."""

from datetime import date
from decimal import Decimal

from app.adapters.data.fake import FakeMarketData
from app.application.calendar_service import TradingCalendar
from app.application.etf.ingest import IngestBatch, apply_batch
from app.application.sip.jobs import check_invariants, decide_all
from app.domain.etf.models import EtfListing
from app.domain.etf.stored import StoredBar
from app.domain.ports import Quote


async def _login(client) -> None:
    response = await client.post("/api/v1/auth/login", json={"password": "test-password"})
    assert response.status_code == 200


async def _etf(container) -> None:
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
    container.market = FakeMarketData(
        {"SMALLCAP": Quote("SMALLCAP", 9900, container.clock.now_utc())}
    )
    container.calendar._cache.set("calendar:0", TradingCalendar(set(), set()))


async def test_a_down_day_is_bought_once_and_replays(client, container) -> None:
    await _login(client)
    await _etf(container)
    created = await client.post(
        "/api/v1/plans",
        json={"name": "Dip", "monthly_budget_inr": 40000, "allocations": [{"symbol": "SMALLCAP", "target_weight": 1}]},
    )
    assert created.status_code == 200
    plan_id = created.json()["id"]
    assert (await client.post(f"/api/v1/plans/{plan_id}/activate")).status_code == 200

    preview = await client.post(f"/api/v1/plans/{plan_id}/preview")
    assert preview.status_code == 200
    assert preview.json()["verdict"] == "BUY"

    first = await decide_all(container)
    second = await decide_all(container)
    assert first[0].id == second[0].id
    assert first[0].verdict == "BUY"

    replay = await client.post(f"/api/v1/decisions/{first[0].id}/replay")
    assert replay.status_code == 200
    assert replay.json()["status"] == "MATCH"

    cash = await client.get(f"/api/v1/ledger/cash?plan_id={plan_id}")
    assert cash.status_code == 200
    assert cash.json()["balanced"] is True
    assert await check_invariants(container) is True
    await container.sip.save_carry(plan_id, {"SMALLCAP": -1})
    assert await check_invariants(container) is False
    holdings = await client.get("/api/v1/holdings")
    assert holdings.json()[0]["symbol"] == "SMALLCAP"
    assert holdings.json()[0]["qty"] > 0

    exported = await client.get("/api/v1/ledger/export.csv?table=orders")
    assert exported.status_code == 200
    assert "SMALLCAP" in exported.text


async def test_override_is_refused_outside_the_window(client, container) -> None:
    await _login(client)
    await _etf(container)
    created = await client.post(
        "/api/v1/plans",
        json={"name": "Dip", "monthly_budget_inr": 10000, "allocations": [{"symbol": "SMALLCAP", "target_weight": 1}]},
    )
    await client.post(f"/api/v1/plans/{created.json()['id']}/activate")
    refused = await client.post("/api/v1/decisions/today/override", json={"action": "skip", "reason": "away"})
    assert refused.status_code == 409
    assert refused.json()["detail"] == "window"
