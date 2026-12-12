"""Forecast one row per enabled model and ETF. The caller stores them after the decision id exists."""

from __future__ import annotations

from dataclasses import replace
from datetime import date
from decimal import Decimal
from pathlib import Path

import joblib

from app.adapters.ml.baselines import AlwaysBuyBaseline, RuleDipBaseline
from app.adapters.ml.saved import SavedModel
from app.application.ml.runs import _feature_spec
from app.domain.ml.features import build_features
from app.domain.ml.ports import Prediction
from app.domain.sip.state import Vote


async def predict_for_decision(
    container, plan, decision, *, trading_date: date | None = None, live: bool = True
) -> list[dict]:
    cfg = await container.config.effective()
    today = trading_date or (container.clock.today_ist() if decision is None else decision.trading_date)
    decision_id = None if decision is None else decision.id
    symbols = [alloc.symbol for alloc in plan.allocations]
    stored = []
    for key in cfg.ml.enabled_models:
        mode = cfg.ml.mode_per_model.get(key, "shadow")
        if mode == "off":
            continue
        model, artifact_path = _model(container, cfg, key)
        for symbol in symbols:
            if key == "jev":
                reused = _reuse_jev(container, symbol, today, cfg.ml.horizon_days, mode, decision_id, live)
                if reused is not None:
                    stored.append(reused)
                    continue
            features, reason = await _features(container, cfg, symbol, today)
            if reason is not None or model is None:
                prediction = Prediction(
                    p_up=None,
                    label="abstain",
                    confidence=None,
                    abstain=True,
                    meta={"reason": reason or "no_artifact"},
                )
            else:
                prediction = await model.predict(features)
                if prediction.abstain and "reason" not in prediction.meta:
                    prediction = replace(prediction, meta={**prediction.meta, "reason": "incomplete"})
            meta = dict(prediction.meta)
            if artifact_path and not prediction.abstain:
                meta["artifact_path"] = artifact_path
            row = {
                "model": key,
                "mode": mode,
                "symbol": symbol,
                "decision_id": decision_id,
                "as_of": today.isoformat(),
                "horizon_days": cfg.ml.horizon_days,
                "p_up": prediction.p_up,
                "label": prediction.label,
                "confidence": prediction.confidence,
                "features": {name: value for name, value in features.items() if name != "complete"},
                "meta": meta,
                "created_at": container.clock.now_utc().isoformat(),
            }
            stored.append(row if decision is None else container.ml.save_prediction(row))
    return stored


def _reuse_jev(container, symbol: str, today: date, horizon: int, mode: str, decision_id, live: bool) -> dict | None:
    as_of = today.isoformat()
    for row in container.ml.list_predictions(model="jev", symbol=symbol):
        if row["as_of"] == as_of and row["horizon_days"] == horizon:
            return {
                "model": "jev",
                "mode": mode,
                "symbol": symbol,
                "decision_id": decision_id,
                "as_of": as_of,
                "horizon_days": horizon,
                "p_up": row["p_up"],
                "label": row["label"],
                "confidence": row["confidence"],
                "features": row.get("features") or {},
                "meta": dict(row.get("meta") or {}),
                "created_at": row.get("created_at"),
            }
    if live:
        return None
    return {
        "model": "jev",
        "mode": mode,
        "symbol": symbol,
        "decision_id": decision_id,
        "as_of": as_of,
        "horizon_days": horizon,
        "p_up": None,
        "label": "abstain",
        "confidence": None,
        "features": {},
        "meta": {"reason": "preview"},
        "created_at": container.clock.now_utc().isoformat(),
    }


def votes_from(rows: list[dict]) -> tuple[Vote, ...]:
    votes = []
    for row in rows:
        if row.get("p_up") is None:
            continue
        votes.append(Vote(row["model"], row["mode"], Decimal(str(row["p_up"]))))
    return tuple(votes)


def _model(container, cfg, key: str):
    if key == "jev":
        return container.jev, None
    if key == "baseline_always":
        return AlwaysBuyBaseline(), None
    if key == "baseline_dip":
        return RuleDipBaseline(cfg.dip_rules.min_drop_pct), None
    path = container.ml.latest_artifact(key)
    if not path or not Path(path).is_file():
        return None, None
    return SavedModel(joblib.load(path)), path


async def _features(container, cfg, symbol: str, today: date) -> tuple[dict, str | None]:
    bars = await container.universe.bars_for(symbol)
    if not any(bar.trading_date == today for bar in bars):
        return {}, "no_bar"
    rows = build_features([bar for bar in bars if bar.trading_date <= today], spec=_feature_spec(cfg.ml))
    match = [row for row in rows if row.trading_date == today]
    if not match:
        return {}, "no_bar"
    latest = match[-1]
    features = dict(latest.values)
    features["complete"] = latest.complete
    if not latest.complete:
        return features, "incomplete"
    return features, None
