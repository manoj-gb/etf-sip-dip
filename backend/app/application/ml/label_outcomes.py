"""Label a prediction once the horizon's closing price is in the past."""

from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal

import numpy as np

from app.application.ml.runs import _metric_view
from app.domain.ml.metrics import compute_metrics
from app.domain.money import inr_to_paise

_WINDOWS = (("live_30d", 30), ("live_90d", 90), ("live_all", None))


async def label_outcomes(container) -> int:
    cfg = await container.config.effective()
    today = container.clock.today_ist()
    threshold = Decimal(str(cfg.ml.label_threshold_pct)) / Decimal(100)
    labelled = 0
    for prediction in container.ml.unresolved():
        outcome = await _outcome(container, prediction, today, threshold)
        if outcome is None:
            continue
        container.ml.save_outcome(prediction["id"], outcome)
        labelled += 1
    if labelled or _resolved(container):
        _publish(container, cfg, today)
    return labelled


async def _outcome(container, prediction: dict, today: date, threshold: Decimal) -> dict | None:
    bars = await container.universe.bars_for(prediction["symbol"])
    ordered = sorted(bars, key=lambda bar: bar.trading_date)
    as_of = date.fromisoformat(prediction["as_of"])
    dates = [bar.trading_date for bar in ordered]
    if as_of not in dates:
        return None
    index = dates.index(as_of)
    horizon = int(prediction["horizon_days"])
    if index + horizon >= len(ordered):
        return None
    end = ordered[index + horizon]
    if end.trading_date > today:
        return None
    buy = ordered[index].close
    if buy == 0:
        return None
    forward = end.close / buy - 1
    if forward > threshold:
        actual = "up"
    elif forward < -threshold:
        actual = "down"
    else:
        actual = "flat"
    correct = None if prediction["label"] == "abstain" else prediction["label"] == actual
    return {
        "resolved_on": today.isoformat(),
        "buy_price_paise": inr_to_paise(buy),
        "end_price_paise": inr_to_paise(end.close),
        "forward_return": format(forward, "f"),
        "actual_up": actual == "up",
        "correct": correct,
    }


def _resolved(container) -> bool:
    return any(row["outcome"] is not None for row in container.ml.list_predictions())


def _publish(container, cfg, today: date) -> None:
    rows = [row for row in container.ml.list_predictions() if row["outcome"] is not None]
    models = sorted({row["model"] for row in rows})
    rng = np.random.default_rng(cfg.ml.bootstrap_seed)
    for model in models:
        mode = cfg.ml.mode_per_model.get(model, "shadow")
        owned = [row for row in rows if row["model"] == model]
        for scope, window in _WINDOWS:
            chosen = [
                row
                for row in owned
                if window is None or date.fromisoformat(row["as_of"]) >= today - timedelta(days=window)
            ]
            payload = _metric_view(
                compute_metrics(
                    [bool(row["outcome"]["actual_up"]) for row in chosen],
                    [0.0 if row["p_up"] is None else float(row["p_up"]) for row in chosen],
                    predicted=[row["label"] for row in chosen],
                    forward_returns=[float(row["outcome"]["forward_return"]) for row in chosen],
                    baseline_returns=[float(row["outcome"]["forward_return"]) for row in chosen],
                    bins=cfg.ml.calibration_bins,
                    bootstrap_samples=cfg.ml.bootstrap_samples,
                    rng=rng,
                )
            )
            container.ml.save_metrics(
                {"model": model, "mode": mode, "scope": scope, "computed_on": today.isoformat(), **payload}
            )
