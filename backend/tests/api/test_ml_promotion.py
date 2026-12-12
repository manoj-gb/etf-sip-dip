"""Gating is refused until the live record beats both baselines, and a weak model steps back."""

from app.application.ml.jobs import run_scheduled


class _Notes:
    def __init__(self) -> None:
        self.messages: list[tuple[str, str]] = []

    async def send(self, event: str, message: str) -> None:
        self.messages.append((event, message))


async def _login(client) -> None:
    response = await client.post("/api/v1/auth/login", json={"password": "test-password"})
    assert response.status_code == 200


async def _limits(container, samples: int) -> None:
    await container.config.save(
        {"ml": {"promotion_min_days": 1, "promotion_min_samples": samples, "calibration_bins": 1}},
        actor="test",
        reason="promotion limits",
    )


def _call(kind: str, symbol: str) -> tuple[str, float]:
    if kind == "good":
        return ("up", 0.9) if symbol == "AAA" else ("down", 0.1)
    if kind == "up":
        return "up", 1.0
    if kind == "weak":
        return "down", 0.2
    return "down", 0.0


def _book(repo, *, weak: bool) -> None:
    dates = ("2026-10-01", "2026-11-01")
    symbols = ("AAA", "BBB")
    actual = {"AAA": True, "BBB": False}
    for model, kind in (("hgb", "weak" if weak else "good"), ("baseline_always", "up"), ("baseline_dip", "down")):
        for as_of in dates:
            for symbol in symbols:
                label, chance = _call(kind, symbol)
                row = repo.save_prediction(
                    {
                        "model": model,
                        "mode": "shadow",
                        "symbol": symbol,
                        "decision_id": None,
                        "as_of": as_of,
                        "horizon_days": 5,
                        "p_up": chance,
                        "label": label,
                        "confidence": chance,
                        "features": {},
                        "meta": {},
                        "created_at": "2026-11-10T09:00:00+00:00",
                    }
                )
                repo.save_outcome(
                    row["id"],
                    {
                        "resolved_on": "2026-11-10",
                        "buy_price_paise": 10000,
                        "end_price_paise": 11000 if actual[symbol] else 9000,
                        "forward_return": "0.1" if actual[symbol] else "-0.1",
                        "actual_up": actual[symbol],
                        "correct": (label == "up") == actual[symbol],
                    },
                )


async def test_gating_is_refused_until_the_record_qualifies(client, container) -> None:
    await _login(client)
    await _limits(container, 4)
    denied = await client.put("/api/v1/ml/models/hgb/mode", json={"mode": "gating", "reason": "too soon"})
    assert denied.status_code == 412
    assert denied.json()["eligible"] is False

    _book(container.ml, weak=False)
    allowed = await client.put("/api/v1/ml/models/hgb/mode", json={"mode": "gating", "reason": "beats baselines"})
    assert allowed.status_code == 200
    assert allowed.json()["mode"] == "gating"
    evidence = await client.get("/api/v1/ml/models/hgb/eligibility")
    assert evidence.status_code == 200
    assert evidence.json()["eligible"] is True
    assert (await container.config.effective()).ml.mode_per_model["hgb"] == "gating"

    stepped = await client.put("/api/v1/ml/models/hgb/mode", json={"mode": "shadow", "reason": "manual"})
    assert stepped.status_code == 200
    assert (await container.config.effective()).ml.mode_per_model["hgb"] == "shadow"


async def test_a_baseline_cannot_gate(client, container) -> None:
    await _login(client)
    denied = await client.put("/api/v1/ml/models/baseline_always/mode", json={"mode": "gating", "reason": "try"})
    assert denied.status_code == 412
    assert "baselines stay in shadow" in denied.json()["reasons"]
    missing = await client.put("/api/v1/ml/models/missing/mode", json={"mode": "shadow", "reason": "no"})
    assert missing.status_code == 404


async def test_labelling_demotes_a_weak_gating_model(container) -> None:
    await _limits(container, 4)
    await container.config.save({"ml": {"mode_per_model": {"hgb": "gating"}}}, actor="test", reason="gate")
    _book(container.ml, weak=True)
    container.notifier = _Notes()
    await run_scheduled(container, "outcome_labelling")
    assert (await container.config.effective()).ml.mode_per_model["hgb"] == "shadow"
    assert any(event == "model_promotion" for event, _message in container.notifier.messages)
    assert any(row.event_type == "ml.promotion" for row in container.audit._repo.rows)


async def test_a_short_gating_model_is_left_in_place(container) -> None:
    await _limits(container, 100)
    await container.config.save({"ml": {"mode_per_model": {"hgb": "gating"}}}, actor="test", reason="gate")
    _book(container.ml, weak=True)
    await run_scheduled(container, "outcome_labelling")
    assert (await container.config.effective()).ml.mode_per_model["hgb"] == "gating"
    assert not any(row.event_type == "ml.promotion" for row in container.audit._repo.rows)
