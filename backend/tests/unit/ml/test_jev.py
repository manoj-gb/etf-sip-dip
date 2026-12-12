"""Jev is called with a recorded System One response. Failures and the budget abstain."""

import json
from pathlib import Path

import httpx

from app.adapters.ml.jev import JevService

FIXTURE = Path(__file__).resolve().parents[2] / "fixtures" / "jev" / "direction_up.json"
FEATURES = {"complete": True, "return_5d": -0.02, "drop_vs_prev_close": 0.015, "rsi_14": 41.0}


class Notes:
    def __init__(self) -> None:
        self.messages: list[str] = []

    async def send(self, _level: str, text: str) -> None:
        self.messages.append(text)


def _service(container, handler, *, api_key: str = "test-key", notifier: Notes | None = None) -> JevService:
    async def sleep(_seconds: float) -> None:
        return None

    return JevService(
        api_key=api_key,
        config=container.config,
        repo=container.ml,
        clock=container.clock,
        notifier=notifier or Notes(),
        transport=httpx.MockTransport(handler),
        sleep=sleep,
    )


def _json(payload: dict, status: int = 200, request_id: str = "req-recorded") -> httpx.Response:
    return httpx.Response(status, json=payload, headers={"x-typesafe-request-id": request_id})


async def test_recorded_choice_becomes_a_prediction(client, container) -> None:
    recorded = json.loads(FIXTURE.read_text(encoding="utf-8"))
    seen: list[dict] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(json.loads(request.content))
        assert request.headers["authorization"] == "Bearer test-key"
        assert request.url.path == "/v1/systemone"
        return _json(recorded)

    service = _service(container, handler)
    prediction = await service.predict(FEATURES)
    assert prediction.abstain is False
    assert prediction.label == "up"
    assert prediction.p_up == 0.7
    assert prediction.confidence == 0.86
    assert prediction.meta["request_id"] == "req-recorded"
    assert prediction.meta["model"] == "jev-1.13.0"
    assert seen[0]["model"] == "jev-1.13.0"
    assert set(seen[0]["questions"]["direction"]["criteria"]) == {"up", "flat", "down"}
    assert "5-day return" in seen[0]["state"]
    assert "return_5d" not in seen[0]["state"]

    logged_in = await client.post("/api/v1/auth/login", json={"password": "test-password"})
    assert logged_in.status_code == 200
    listed = await client.get("/api/v1/ml/jev/usage")
    assert listed.status_code == 200
    usage = listed.json()
    assert usage["calls"] == 1
    assert usage["failures"] == 0
    assert usage["remaining"] == usage["budget"] - 1
    assert usage["input_tokens"] == 120
    assert usage["versions"] == ["jev-1.13.0"]


async def test_http_failure_retries_then_abstains(container) -> None:
    calls = {"n": 0}

    def handler(_request: httpx.Request) -> httpx.Response:
        calls["n"] += 1
        return _json({"detail": "unavailable"}, status=503)

    service = _service(container, handler)
    prediction = await service.predict(FEATURES)
    assert prediction.abstain is True
    assert prediction.meta["reason"] == "error"
    assert calls["n"] == 3
    usage = container.ml.jev_usage("2026-11-10")
    assert usage["calls"] == 1
    assert usage["failures"] == 1


async def test_one_retry_can_recover(container) -> None:
    recorded = json.loads(FIXTURE.read_text(encoding="utf-8"))
    calls = {"n": 0}

    def handler(_request: httpx.Request) -> httpx.Response:
        calls["n"] += 1
        if calls["n"] == 1:
            return _json({"detail": "unavailable"}, status=503)
        return _json(recorded)

    service = _service(container, handler)
    prediction = await service.predict(FEATURES)
    assert calls["n"] == 2
    assert prediction.label == "up"
    assert container.ml.jev_usage("2026-11-10")["failures"] == 0


async def test_budget_stops_the_second_call(container) -> None:
    await container.config.save({"ml": {"jev_daily_call_budget": 1}}, actor="test", reason="budget")
    recorded = json.loads(FIXTURE.read_text(encoding="utf-8"))
    calls = {"n": 0}

    def handler(_request: httpx.Request) -> httpx.Response:
        calls["n"] += 1
        return _json(recorded)

    service = _service(container, handler)
    first = await service.predict(FEATURES)
    second = await service.predict(FEATURES)
    assert first.label == "up"
    assert second.abstain is True
    assert second.meta["reason"] == "budget"
    assert calls["n"] == 1
    assert container.ml.jev_usage("2026-11-10")["calls"] == 1


async def test_low_confidence_and_version_mismatch_abstain(container) -> None:
    await container.config.save({"ml": {"jev_min_confidence": 0.2}}, actor="test", reason="margin")
    recorded = json.loads(FIXTURE.read_text(encoding="utf-8"))
    recorded["answers"]["direction"]["confidence"] = 0.1

    def low(_request: httpx.Request) -> httpx.Response:
        return _json(recorded, request_id="req-low")

    unsure = await _service(container, low).predict(FEATURES)
    assert unsure.abstain is True
    assert unsure.meta["reason"] == "low_confidence"
    assert unsure.meta["probabilities"]["up"] == 0.7

    mismatched = json.loads(FIXTURE.read_text(encoding="utf-8"))
    mismatched["model"] = "jev-9.9.9"
    notes = Notes()

    def wrong(_request: httpx.Request) -> httpx.Response:
        return _json(mismatched, request_id="req-wrong")

    refused = await _service(container, wrong, notifier=notes).predict(FEATURES)
    assert refused.abstain is True
    assert refused.meta["reason"] == "version_mismatch"
    assert refused.meta["model"] == "jev-9.9.9"
    assert any("jev-9.9.9" in message for message in notes.messages)


async def test_missing_key_does_not_call(container) -> None:
    def handler(_request: httpx.Request) -> httpx.Response:
        raise AssertionError("no key means no request")

    service = _service(container, handler, api_key="")
    prediction = await service.predict(FEATURES)
    assert prediction.abstain is True
    assert prediction.meta["reason"] == "no_key"
    assert container.ml.jev_usage("2026-11-10")["calls"] == 0


async def test_a_quote_keeps_budget_failures_and_the_breaker_for_the_live_call(container) -> None:
    recorded = json.loads(FIXTURE.read_text(encoding="utf-8"))
    notes = Notes()
    stage = {"quote": True}

    def handler(_request: httpx.Request) -> httpx.Response:
        if stage["quote"]:
            stage["quote"] = False
            return _json({"detail": "unavailable"}, status=503)
        return _json(recorded)

    service = _service(container, handler, notifier=notes)
    quoted = await service.quote(FEATURES)
    assert quoted.abstain is True
    assert quoted.meta["reason"] == "error"
    usage = container.ml.jev_usage("2026-11-10")
    assert usage["calls"] == 0
    assert usage["failures"] == 0
    assert notes.messages == []

    scored = await service.quote(FEATURES)
    assert scored.label == "up"
    assert scored.meta["accounted"] is False
    assert container.ml.jev_usage("2026-11-10")["calls"] == 0
    assert notes.messages == []
