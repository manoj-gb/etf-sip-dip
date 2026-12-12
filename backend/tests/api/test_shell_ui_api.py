"""UI shell endpoints from specs/006-ui-design-system/contracts/openapi.yaml."""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta

from httpx import ASGITransport, AsyncClient

from app.api import http as http_api
from app.application.container import build_container
from app.application.etf.ingest import IngestBatch, apply_batch
from app.core.clock import FakeClock
from app.domain.etf.models import EtfListing
from app.domain.etf.stored import IngestRun
from app.domain.sip.stored import StoredDecision
from app.main import create_app
from tests.conftest import FAST_HASHER


async def _login(client) -> None:
    response = await client.post("/api/v1/auth/login", json={"password": "test-password"})
    assert response.status_code == 200


async def test_shell_status_requires_login(client) -> None:
    assert (await client.get("/api/v1/shell/status")).status_code == 401
    assert (await client.get("/api/v1/search", params={"q": "NIFTY"})).status_code == 401


async def test_shell_status_uses_calendar_and_reports_stale_when_quotes_are_missing(client) -> None:
    await _login(client)
    body = (await client.get("/api/v1/shell/status")).json()
    assert body["mode"] == "paper"
    assert body["kill_switch"] is False
    assert body["market_status"] == "open"  # 2026-11-10 14:30 IST, trading day
    assert "now_ist" in body
    assert body["stale_data"] is True
    assert body["quotes_updated_at"] is None


async def _save_special_session(client, day: str, open_: str, close: str) -> None:
    response = await client.put(
        "/api/v1/config",
        json={
            "changes": {"market": {"special_sessions": [{"date": day, "open": open_, "close": close}]}},
            "reason": "special session",
        },
    )
    assert response.status_code == 200


async def test_shell_status_is_closed_during_regular_hours_when_today_is_an_evening_special_session(
    client,
) -> None:
    await _login(client)
    await _save_special_session(client, "2026-11-10", "18:15", "19:15")
    body = (await client.get("/api/v1/shell/status")).json()
    assert body["market_status"] == "closed"  # 14:30 IST, outside 18:15-19:15


async def test_shell_status_is_open_during_an_evening_special_session(settings) -> None:
    async def holidays(_market, _timeout):
        return {date(2026, 11, 12): "Test holiday"}

    clock = FakeClock(datetime(2026, 11, 10, 13, 0, tzinfo=UTC))  # 18:30 IST
    container = build_container(settings, clock=clock, hasher=FAST_HASHER, holiday_fetcher=holidays)
    app = create_app(container)
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as http:
        await _login(http)
        await _save_special_session(http, "2026-11-10", "18:15", "19:15")
        body = (await http.get("/api/v1/shell/status")).json()
    assert body["market_status"] == "open"


async def test_shell_status_is_open_during_a_weekend_special_session(settings) -> None:
    async def holidays(_market, _timeout):
        return {date(2026, 11, 12): "Test holiday"}

    clock = FakeClock(datetime(2026, 11, 14, 13, 0, tzinfo=UTC))  # Saturday 18:30 IST
    container = build_container(settings, clock=clock, hasher=FAST_HASHER, holiday_fetcher=holidays)
    app = create_app(container)
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as http:
        await _login(http)
        await _save_special_session(http, "2026-11-14", "18:15", "19:15")
        body = (await http.get("/api/v1/shell/status")).json()
    assert body["market_status"] == "open"


async def test_shell_status_keeps_regular_decision_window_and_cutoff(settings) -> None:
    async def holidays(_market, _timeout):
        return {date(2026, 11, 12): "Test holiday"}

    async def status_at(clock: FakeClock) -> str:
        container = build_container(settings, clock=clock, hasher=FAST_HASHER, holiday_fetcher=holidays)
        app = create_app(container)
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as http:
            await _login(http)
            body = (await http.get("/api/v1/shell/status")).json()
        return body["market_status"]

    assert await status_at(FakeClock(datetime(2026, 11, 10, 9, 35, tzinfo=UTC))) == "decision_window"  # 15:05 IST
    assert await status_at(FakeClock(datetime(2026, 11, 10, 9, 55, tzinfo=UTC))) == "post_cutoff"  # 15:25 IST


async def test_shell_status_closes_the_market_on_an_nse_holiday(settings) -> None:
    async def holidays(_market, _timeout):
        return {date(2026, 11, 12): "Test holiday"}

    clock = FakeClock(datetime(2026, 11, 12, 6, 0, tzinfo=UTC))
    container = build_container(settings, clock=clock, hasher=FAST_HASHER, holiday_fetcher=holidays)
    app = create_app(container)
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as http:
        await _login(http)
        body = (await http.get("/api/v1/shell/status")).json()
    assert body["market_status"] == "closed"


async def test_shell_status_is_fresh_on_monday_when_friday_bars_were_ingested_recently(settings) -> None:
    async def holidays(_market, _timeout):
        return {date(2026, 11, 12): "Test holiday"}

    clock = FakeClock(datetime(2026, 11, 16, 4, 0, tzinfo=UTC))  # Monday 09:30 IST
    container = build_container(settings, clock=clock, hasher=FAST_HASHER, holiday_fetcher=holidays)
    listing = EtfListing(
        "NIFTYBEES",
        "INF204KB14I2",
        "Nippon India ETF Nifty 50 BeES",
        date(2002, 1, 8),
        "Nifty 50",
        "EQUITY",
        "nse_etf_list",
    )
    await apply_batch(container.universe, IngestBatch([listing], [], [], [], [], []))
    await container.universe.save_snapshot("NIFTYBEES", date(2026, 11, 13), {})
    await container.universe.add_ingest(
        IngestRun(
            id=0,
            source="eod_data",
            trading_date=date(2026, 11, 13),
            status="succeeded",
            rows=1,
            error=None,
            started_at=datetime(2026, 11, 16, 3, 20, tzinfo=UTC),
            finished_at=datetime(2026, 11, 16, 3, 30, tzinfo=UTC),
        )
    )
    app = create_app(container)
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as http:
        await _login(http)
        body = (await http.get("/api/v1/shell/status")).json()
    assert body["stale_data"] is False
    assert body["quotes_updated_at"] == "2026-11-16T03:30:00+00:00"


async def test_search_returns_matching_etfs_and_pages(client, container) -> None:
    listing = EtfListing(
        "NIFTYBEES",
        "INF204KB14I2",
        "Nippon India ETF Nifty 50 BeES",
        date(2002, 1, 8),
        "Nifty 50",
        "EQUITY",
        "nse_etf_list",
    )
    await apply_batch(container.universe, IngestBatch([listing], [], [], [], [], []))
    await _login(client)

    etf_hits = (await client.get("/api/v1/search", params={"q": "NIFTYBEES"})).json()["items"]
    assert any(item["kind"] == "etf" and item["path"] == "/screener/NIFTYBEES" for item in etf_hits)

    page_hits = (await client.get("/api/v1/search", params={"q": "Settings"})).json()["items"]
    assert any(item["kind"] == "page" and item["path"] == "/settings" for item in page_hits)


async def test_search_finds_decisions_without_hydrating_full_snapshots(client, container) -> None:
    await container.sip.insert_decision(
        StoredDecision(
            id="dec-search-1",
            plan_id=1,
            trading_date=date(2026, 11, 10),
            verdict="BUY_DIP",
            reasons=["dip"],
            snapshot={"heavy": True},
            per_etf=[],
            carry_before={},
            carry_after={},
            model_votes=[],
            config_version=1,
            evaluated_at=datetime(2026, 11, 10, 9, 50, tzinfo=UTC),
        )
    )
    await _login(client)

    async def boom(*_args, **_kwargs):
        raise AssertionError("search must not load full decision snapshots")

    container.sip.list_decisions = boom
    hits = (await client.get("/api/v1/search", params={"q": "BUY_DIP"})).json()["items"]
    assert any(item["kind"] == "decision" and item["id"] == "dec-search-1" for item in hits)


async def test_search_keeps_the_newest_decision_matches_when_results_are_capped(client, container) -> None:
    for offset in range(21):
        day = date(2026, 10, 1) + timedelta(days=offset)
        await container.sip.insert_decision(
            StoredDecision(
                id=f"dec-cap-{offset:02d}",
                plan_id=1,
                trading_date=day,
                verdict="BUY",
                reasons=[],
                snapshot={},
                per_etf=[],
                carry_before={},
                carry_after={},
                model_votes=[],
                config_version=1,
                evaluated_at=datetime(2026, 10, 1, 9, 50, tzinfo=UTC),
            )
        )
    await _login(client)
    hits = (await client.get("/api/v1/search", params={"q": "BUY"})).json()["items"]
    decision_ids = [item["id"] for item in hits if item["kind"] == "decision"]
    assert "dec-cap-20" in decision_ids
    assert "dec-cap-00" not in decision_ids


async def test_kill_switch_retry_with_same_idempotency_key_does_not_write_a_second_version(client) -> None:
    await _login(client)
    headers = {"Idempotency-Key": "kill-switch-once"}
    first = await client.put("/api/v1/risk/kill-switch", json={"enabled": True}, headers=headers)
    assert first.status_code == 200
    versions_after_first = (await client.get("/api/v1/config/versions")).json()
    replay = await client.put("/api/v1/risk/kill-switch", json={"enabled": True}, headers=headers)
    assert replay.status_code == 200
    assert replay.json()["enabled"] is True
    versions_after_replay = (await client.get("/api/v1/config/versions")).json()
    assert len(versions_after_replay) == len(versions_after_first)

    http_api._kill_switch_by_idempotency.clear()
    replay_after_restart = await client.put("/api/v1/risk/kill-switch", json={"enabled": True}, headers=headers)
    assert replay_after_restart.status_code == 200
    versions_after_restart = (await client.get("/api/v1/config/versions")).json()
    assert len(versions_after_restart) == len(versions_after_first)


async def test_kill_switch_same_idempotency_key_with_opposite_body_is_rejected(client) -> None:
    await _login(client)
    headers = {"Idempotency-Key": "kill-switch-reuse"}
    first = await client.put("/api/v1/risk/kill-switch", json={"enabled": True}, headers=headers)
    assert first.status_code == 200
    conflict = await client.put("/api/v1/risk/kill-switch", json={"enabled": False}, headers=headers)
    assert conflict.status_code == 409
    status = (await client.get("/api/v1/shell/status")).json()
    assert status["kill_switch"] is True
    versions_after_conflict = (await client.get("/api/v1/config/versions")).json()
    released = await client.put(
        "/api/v1/risk/kill-switch",
        json={"enabled": False},
        headers={"Idempotency-Key": "kill-switch-release"},
    )
    assert released.status_code == 200
    assert released.json()["enabled"] is False
    assert (await client.get("/api/v1/shell/status")).json()["kill_switch"] is False
    versions_after_release = (await client.get("/api/v1/config/versions")).json()
    assert len(versions_after_release) == len(versions_after_conflict) + 1


async def test_kill_switch_replay_after_release_and_restart_does_not_reengage(client) -> None:
    await _login(client)
    engage = {"Idempotency-Key": "kill-engage-once"}
    assert (await client.put("/api/v1/risk/kill-switch", json={"enabled": True}, headers=engage)).status_code == 200
    released = await client.put(
        "/api/v1/risk/kill-switch",
        json={"enabled": False},
        headers={"Idempotency-Key": "kill-release-once"},
    )
    assert released.status_code == 200
    http_api._kill_switch_by_idempotency.clear()
    replay = await client.put("/api/v1/risk/kill-switch", json={"enabled": True}, headers=engage)
    assert replay.status_code == 200
    assert replay.json()["enabled"] is True
    assert (await client.get("/api/v1/shell/status")).json()["kill_switch"] is False


async def test_kill_switch_opposite_body_after_restart_is_still_rejected(client) -> None:
    await _login(client)
    headers = {"Idempotency-Key": "kill-survive-restart"}
    assert (await client.put("/api/v1/risk/kill-switch", json={"enabled": True}, headers=headers)).status_code == 200
    http_api._kill_switch_by_idempotency.clear()
    conflict = await client.put("/api/v1/risk/kill-switch", json={"enabled": False}, headers=headers)
    assert conflict.status_code == 409
    assert (await client.get("/api/v1/shell/status")).json()["kill_switch"] is True
