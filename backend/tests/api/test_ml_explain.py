"""Explain shows feature contributions for a saved model and the Jev state for Jev."""

import io
from datetime import date, timedelta
from decimal import Decimal
from types import SimpleNamespace

import joblib

from app.adapters.ml.artifacts import write_artifact
from app.adapters.ml.tabular import HgbModel
from app.application.ml.jobs import run_scheduled
from app.application.ml.predict_day import predict_for_decision
from app.domain.ml.dataset import Sample
from app.domain.ml.train_spec import TrainSpec


async def _login(client) -> None:
    response = await client.post("/api/v1/auth/login", json={"password": "test-password"})
    assert response.status_code == 200


def _fit(tmp_path) -> str:
    spec = TrainSpec(1, 0.5, 2, 0.1, 20, 1.0, (2,), 5, 1)
    rows = []
    for index in range(40):
        signal = 1.0 if index % 2 == 0 else 0.0
        rows.append(
            Sample(
                "ETF",
                date(2024, 1, 1) + timedelta(days=index),
                (("signal", signal), ("noise", (index % 5) * 0.01)),
                signal == 1.0,
                Decimal("0.01"),
            )
        )
    model = HgbModel(spec)
    model.fit(rows)
    path, _digest = write_artifact(tmp_path, model.artifact_payload or b"")
    return str(path)


def _stamped(tmp_path, source: str, marker: str) -> str:
    blob = joblib.load(source)
    blob["marker"] = marker
    buffer = io.BytesIO()
    joblib.dump(blob, buffer)
    path, _digest = write_artifact(tmp_path, buffer.getvalue())
    return str(path)


async def test_explain_ranks_the_trained_feature_and_shows_jev_state(client, container, tmp_path) -> None:
    await _login(client)
    await container.config.save(
        {"ml": {"explain_method": "permutation", "explain_top_n": 2}},
        actor="test",
        reason="explain",
    )
    container.ml.save_run(
        {
            "model": "hgb",
            "mode": "shadow",
            "kind": "train",
            "artifact_path": _fit(tmp_path),
            "artifact_hash": "test",
            "status": "succeeded",
        }
    )
    for index in range(6):
        container.ml.save_prediction(
            {
                "model": "hgb",
                "mode": "shadow",
                "symbol": f"BG{index}",
                "decision_id": None,
                "as_of": "2026-11-01",
                "horizon_days": 5,
                "p_up": 0.1,
                "label": "down",
                "confidence": 0.8,
                "features": {"signal": 0.0, "noise": 0.0},
                "meta": {},
                "created_at": "2026-11-10T09:00:00+00:00",
            }
        )
    target = container.ml.save_prediction(
        {
            "model": "hgb",
            "mode": "shadow",
            "symbol": "ETF",
            "decision_id": None,
            "as_of": "2026-11-10",
            "horizon_days": 5,
            "p_up": 0.9,
            "label": "up",
            "confidence": 0.9,
            "features": {"signal": 1.0, "noise": 0.02},
            "meta": {},
            "created_at": "2026-11-10T09:00:00+00:00",
        }
    )
    explained = await client.get(f"/api/v1/ml/predictions/{target['id']}/explain")
    assert explained.status_code == 200
    body = explained.json()
    assert body["method"] == "permutation"
    assert body["contributions"][0]["feature"] == "signal"

    jev = container.ml.save_prediction(
        {
            "model": "jev",
            "mode": "shadow",
            "symbol": "ETF",
            "decision_id": None,
            "as_of": "2026-11-10",
            "horizon_days": 5,
            "p_up": 0.7,
            "label": "up",
            "confidence": 0.86,
            "features": {"rsi_14": 42.0},
            "meta": {"probabilities": {"up": 0.7, "flat": 0.2, "down": 0.1}},
            "created_at": "2026-11-10T09:00:00+00:00",
        }
    )
    state = await client.get(f"/api/v1/ml/predictions/{jev['id']}/explain")
    assert state.status_code == 200
    assert state.json()["method"] == "state"
    assert state.json()["state"]["rsi_14"] == 42.0
    assert state.json()["probabilities"]["up"] == 0.7
    missing = await client.get("/api/v1/ml/predictions/999/explain")
    assert missing.status_code == 404


async def test_explain_uses_the_artifact_that_made_the_prediction(client, container, tmp_path, monkeypatch) -> None:
    await _login(client)
    await container.config.save(
        {"ml": {"explain_method": "permutation", "explain_top_n": 1}},
        actor="test",
        reason="explain",
    )
    original = _fit(tmp_path)
    newer = _stamped(tmp_path, original, "retrained")
    container.ml.save_run(
        {"model": "hgb", "kind": "train", "artifact_path": newer, "artifact_hash": "newer", "status": "succeeded"}
    )
    target = container.ml.save_prediction(
        {
            "model": "hgb",
            "mode": "shadow",
            "symbol": "ETF",
            "decision_id": None,
            "as_of": "2026-11-10",
            "horizon_days": 5,
            "p_up": 0.9,
            "label": "up",
            "confidence": 0.9,
            "features": {"signal": 1.0, "noise": 0.0},
            "meta": {"artifact_path": original},
            "created_at": "2026-11-10T09:00:00+00:00",
        }
    )
    loaded: list[str] = []
    real_load = joblib.load

    def spy(path, *args, **kwargs):
        loaded.append(str(path))
        return real_load(path, *args, **kwargs)

    monkeypatch.setattr("app.application.ml.explain.joblib.load", spy)

    explained = await client.get(f"/api/v1/ml/predictions/{target['id']}/explain")

    assert explained.status_code == 200
    assert original != newer
    assert loaded == [original]


async def test_a_live_prediction_remembers_its_artifact(container, tmp_path, monkeypatch) -> None:
    path = _fit(tmp_path)
    container.ml.save_run(
        {"model": "hgb", "kind": "train", "artifact_path": path, "artifact_hash": "train", "status": "succeeded"}
    )

    async def ready(*_args, **_kwargs):
        return {"signal": 1.0, "noise": 0.0, "complete": True}, None

    monkeypatch.setattr("app.application.ml.predict_day._features", ready)
    plan = SimpleNamespace(allocations=[SimpleNamespace(symbol="ETF")])

    rows = await predict_for_decision(container, plan, None, trading_date=date(2026, 11, 10))

    hgb = next(row for row in rows if row["model"] == "hgb")
    assert hgb["meta"]["artifact_path"] == path
    assert hgb["label"] != "abstain"


async def test_retrain_trains_and_flags_drift(container, monkeypatch) -> None:
    seen = {}

    async def fake_start(_universe, _repo, _cfg, *, models, kind, seed, config_dir="config"):
        seen["kind"] = kind
        seen["models"] = models
        return [{"model": "hgb"}]

    monkeypatch.setattr("app.application.ml.retrain.start_run", fake_start)
    await container.config.save(
        {"ml": {"psi_bins": 4, "psi_alert": 0.25, "psi_recent_days": 10, "psi_reference_days": 10}},
        actor="test",
        reason="drift windows",
    )
    for offset, value in enumerate((0.0, 0.2, 0.4, 0.6, 0.8, 1.0)):
        container.ml.save_prediction(_row("2026-10-21", offset, value))
    for offset, value in enumerate((5.0, 5.2, 5.4, 5.6, 5.8, 6.0)):
        container.ml.save_prediction(_row("2026-11-05", offset, value))

    class _Notes:
        def __init__(self) -> None:
            self.messages: list[tuple[str, str]] = []

        async def send(self, event: str, message: str) -> None:
            self.messages.append((event, message))

    container.notifier = _Notes()
    assert await run_scheduled(container, "retrain") == 1
    assert seen == {"kind": "train", "models": []}
    drift = container.ml.latest_drift()
    assert drift is not None
    assert any(flag["feature"] == "level" for flag in drift["flags"])
    assert any(event == "model_drift" for event, _message in container.notifier.messages)
    assert any(row.event_type == "ml.drift" for row in container.audit._repo.rows)


async def test_retrain_with_no_history_does_not_fail(container) -> None:
    assert await run_scheduled(container, "retrain") == 0


def _row(day: str, offset: int, value: float) -> dict:
    return {
        "model": "hgb",
        "mode": "shadow",
        "symbol": f"S{offset}",
        "decision_id": None,
        "as_of": day,
        "horizon_days": 5,
        "p_up": 0.5,
        "label": "up",
        "confidence": 0.5,
        "features": {"level": value},
        "meta": {},
        "created_at": "2026-11-10T09:00:00+00:00",
    }
