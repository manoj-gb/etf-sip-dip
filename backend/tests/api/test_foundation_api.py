async def _login(client, password: str = "test-password") -> None:
    response = await client.post("/api/v1/auth/login", json={"password": password})
    assert response.status_code == 200, response.text
    assert "httponly" in response.headers["set-cookie"].lower()
    assert "samesite=strict" in response.headers["set-cookie"].lower()


async def test_config_audit_jobs_and_risk(client) -> None:
    assert (await client.get("/api/v1/config")).status_code == 401
    assert (await client.post("/api/v1/auth/login", json={"password": "nope"})).status_code == 401
    await _login(client)

    rejected = await client.put(
        "/api/v1/config",
        json={"changes": {"schedule": {"decision_window_start": "15:25"}}, "reason": "bad"},
    )
    assert rejected.status_code == 422
    assert rejected.json()["errors"][0]["path"] == "schedule.decision_window_start"

    saved = await client.put(
        "/api/v1/config",
        json={
            "changes": {
                "schedule": {"decision_window_start": "15:05"},
                "market": {"holiday_retry_sec": 600},
            },
            "reason": "shift",
        },
    )
    assert saved.status_code == 200
    assert saved.json()["id"] >= 1

    preview = await client.put(
        "/api/v1/config",
        params={"dry_run": "true"},
        json={"changes": {"schedule": {"decision_window_start": "15:06"}}, "reason": "preview"},
    )
    assert preview.status_code == 200
    assert preview.json()["id"] == 0

    audit = await client.get("/api/v1/audit", params={"event_type": "config.changed"})
    assert audit.status_code == 200
    assert audit.json()["items"]

    versions = await client.get("/api/v1/config/versions")
    first = versions.json()[0]["id"]
    rolled = await client.post(f"/api/v1/config/versions/{first}/rollback")
    assert rolled.status_code == 201
    body = (await client.get("/api/v1/config")).json()
    assert body["schedule"]["decision_window_start"].startswith("15:05")

    exported = await client.get("/api/v1/config/export")
    assert exported.status_code == 200
    assert "test-password" not in exported.text

    health = await client.get("/api/v1/health")
    assert health.status_code == 200
    assert health.json()["db"] is True
    assert (await client.get("/api/v1/health/live")).json()["status"] == "ok"
    assert (await client.get("/api/v1/health/ready")).status_code == 200

    jobs = await client.get("/api/v1/jobs")
    assert any(job["name"] == "decision_window" for job in jobs.json())
    month = await client.get("/api/v1/calendar", params={"month": "2026-11"})
    assert any(day["date"] == "2026-11-10" for day in month.json())

    ran = await client.post("/api/v1/jobs/pre_check/run")
    assert ran.status_code == 202
    again = await client.post("/api/v1/jobs/pre_check/run")
    assert again.status_code == 409

    assert (await client.put("/api/v1/risk/kill-switch", json={"enabled": True})).json()["enabled"] is True

    demo_headers = {"Idempotency-Key": "foundation-demo-idem"}
    placed = await client.post(
        "/api/v1/orders/demo",
        json={"symbol": "DEMOETF", "amount_inr": "1500"},
        headers=demo_headers,
    )
    assert placed.status_code == 200
    order_id = placed.json()["order"]["id"]
    replayed = await client.post(
        "/api/v1/orders/demo",
        json={"symbol": "DEMOETF", "amount_inr": "1500"},
        headers=demo_headers,
    )
    assert replayed.json()["order"]["id"] == order_id
    listed = await client.get("/api/v1/orders/demo")
    assert listed.status_code == 200
    assert any(row["id"] == order_id for row in listed.json())
    blocked = await client.put("/api/v1/risk/mode", json={"mode": "live", "confirmation": "ENABLE LIVE"})
    assert blocked.status_code == 412

    keyed = await client.get("/api/v1/config", headers={"x-api-key": "test-api-key"})
    assert keyed.status_code == 200


async def test_viewer_is_read_only(client) -> None:
    await _login(client)
    enabled = await client.put(
        "/api/v1/config",
        json={"changes": {"auth": {"viewer_enabled": True}}, "reason": "viewer"},
    )
    assert enabled.status_code == 200
    await _login(client, "viewer-password")
    denied = await client.put(
        "/api/v1/config",
        json={"changes": {"schedule": {"decision_window_start": "15:04"}}, "reason": "no"},
    )
    assert denied.status_code == 403
    assert (await client.get("/api/v1/config")).status_code == 200
    demo_denied = await client.post(
        "/api/v1/orders/demo",
        json={"symbol": "DEMOETF", "amount_inr": "1500"},
        headers={"Idempotency-Key": "viewer-demo-idem"},
    )
    assert demo_denied.status_code == 403
    assert (await client.get("/api/v1/orders/demo")).status_code == 200


async def test_openapi_groups_the_routes(client) -> None:
    spec = (await client.get("/openapi.json")).json()
    names = [tag["name"] for tag in spec["tags"]]
    assert names == [
        "Health",
        "Auth",
        "Config",
        "Audit",
        "Jobs",
        "Calendar",
        "Risk",
        "ETF screener",
        "Saved screens",
        "SIP",
        "Model lab",
        "UI",
    ]
    assert spec["paths"]["/api/v1/auth/login"]["post"]["tags"] == ["Auth"]
    screen = spec["paths"]["/api/v1/etfs"]["post"]
    assert screen["tags"] == ["ETF screener"]
    assert "NSE" in screen["description"]
