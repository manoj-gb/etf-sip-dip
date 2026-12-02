"""Screener API over the in-memory universe."""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from app.application.etf.ingest import IngestBatch, apply_batch
from app.domain.etf.models import EtfListing
from app.domain.etf.stored import StoredBar


async def _login(client) -> None:
    response = await client.post("/api/v1/auth/login", json={"password": "test-password"})
    assert response.status_code == 200


async def test_screen_detail_compare_screens_and_basket(client, container) -> None:
    listing = EtfListing(
        "SMALLCAP", "INF000000001", "Small ETF", date(2020, 1, 8), "Nifty Smallcap 250", "EQUITY", "nse_etf_list"
    )
    await apply_batch(container.universe, IngestBatch([listing], [], [], [], [], []))
    await container.universe.upsert_bars(
        [
            StoredBar(
                "SMALLCAP",
                date(2026, 11, 10),
                Decimal("110"),
                Decimal("110"),
                Decimal("110"),
                Decimal("110"),
                Decimal("110"),
                1,
                Decimal("1100"),
                "nse_bhavcopy",
            )
        ]
    )
    await container.universe.save_snapshot(
        "SMALLCAP",
        date(2026, 11, 10),
        {
            "expense_ratio_pct": {
                "value": "0.200000",
                "unit": "pct",
                "reason": None,
                "as_of": "2026-11-10",
                "source": "amfi_ter",
            }
        },
    )
    await _login(client)

    screened = await client.post(
        "/api/v1/etfs",
        json={"categories": ["EQUITY"], "filters": [{"metric": "expense_ratio_pct", "max": 0.3}]},
    )
    assert screened.status_code == 200
    assert screened.json()["total"] == 1
    assert screened.json()["items"][0]["metrics"]["expense_ratio_pct"]["source"] == "amfi_ter"
    assert screened.json()["stale"] is True

    unknown = await client.post("/api/v1/etfs", json={"filters": [{"metric": "nope"}]})
    assert unknown.status_code == 422

    detail = await client.get("/api/v1/etfs/SMALLCAP")
    assert detail.status_code == 200
    assert detail.json()["isin"] == "INF000000001"
    assert (await client.get("/api/v1/etfs/MISSING")).status_code == 404

    bars = await client.get("/api/v1/etfs/SMALLCAP/bars")
    assert bars.json()["items"][0]["close"] == "110"

    compared = await client.get("/api/v1/etfs/compare", params={"symbols": "A,B,C,D,E"})
    assert compared.status_code == 422

    presets = await client.get("/api/v1/screens")
    assert {item["name"] for item in presets.json()["items"]} >= {"Liquid smallcap"}
    preset_id = presets.json()["items"][0]["id"]
    assert (await client.delete(f"/api/v1/screens/{preset_id}")).status_code == 403

    saved = await client.post(
        "/api/v1/screens",
        json={"name": "Mine", "filters": {"categories": ["EQUITY"]}, "sort": None},
    )
    assert saved.status_code == 201
    assert (await client.delete(f"/api/v1/screens/{saved.json()['id']}")).status_code == 204

    basket = await client.post("/api/v1/etfs/SMALLCAP/basket")
    assert basket.status_code == 200
    assert basket.json()["items"][0]["target_weight"] == "0"

    refresh = await client.post("/api/v1/etfs/refresh")
    assert refresh.status_code == 202
    runs = await client.get("/api/v1/etfs/ingest-runs")
    assert runs.json()["items"][0]["status"] in {"skipped", "succeeded", "failed"}

    exported = await client.post("/api/v1/etfs/export.csv", json={"categories": ["EQUITY"]})
    assert exported.status_code == 200
    assert exported.text.splitlines()[0].startswith("symbol,name,category")
    assert "SMALLCAP" in exported.text

    catalogue = await client.get("/api/v1/etfs/metrics")
    assert any(item["key"] == "expense_ratio_pct" for item in catalogue.json()["metrics"])
