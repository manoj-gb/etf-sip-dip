# Implementation Plan: ML Model Lab

**Branch**: `004-ml-model-lab` | **Spec**: [spec.md](spec.md)

## Summary
Past-only feature pipeline, `ModelPort` with sklearn/XGBoost/LightGBM/ensemble/Jev adapters, walk-forward evaluator, prediction/outcome store, promotion engine, and Model Lab UI.

## Technical Context
**Language**: Python 3.12 | **Dependencies**: scikit-learn, xgboost, lightgbm, pandas, numpy, shap (optional), joblib, typesafe-sdk (Jev), tenacity | **Storage**: PostgreSQL + artifact dir `data/models/` (hash-addressed) | **Testing**: pytest; leakage tests; golden metric tests; Jev tested against recorded fixtures (no live calls in CI) | **Constraints**: Jev daily call budget; training CPU-only | **Scale**: ~3-10 ETFs x ~2,500 days

## Constitution Check
V enforced by leakage tests, baselines, shadow default. III thresholds/horizons configurable. VII models behind port, no new infra. PASS.

## Project Structure
```text
backend/app/
  domain/ml/ features.py, labels.py, metrics.py, walk_forward.py, promotion.py, ports.py
  application/ml/ build_dataset.py, train.py, evaluate.py, predict_day.py, label_outcomes.py, promote.py
  adapters/ml/ baselines.py, sk_models.py, boosting.py, ensemble.py, jev.py, artifacts.py
  api/routers/ml.py
frontend/src/pages/model-lab/
```

## Key Decisions
- **Dataset**: one row per (etf, date). Features at close of day t (or 15:00 snapshot when available); label from `buy_price[t]` (the price we'd pay) to `close[t+N]`.
- **Walk-forward**: expanding train, test windows of `test_days` (default 60), embargo N days; aggregate over folds. Hyperparameters: fixed defaults plus small grid per fold inside train only.
- **Ensemble**: stacking of logreg + HGB + XGB + LGBM by average of calibrated probabilities (isotonic fit on validation fold); weights configurable.
- **Calibration**: report Brier and reliability; apply Platt/isotonic where it improves validation Brier.
- **Jev**: state = JSON of normalized features (returns, RSI, distance to SMAs, drop today, vol, VIX) with natural-language field names; question `Choice(instructions="Over the next N trading days will this ETF close above today's price?", criteria={"up": ..., "flat": ..., "down": ...})`; stored `request_id`, `model`; pinned `jev-1.13.0`; async client with timeout 8 s, 2 retries; abstain on error. Evaluated through the same metrics as other models using p_up from choice probabilities.
- **Promotion**: ADR-005 rules in `domain/ml/promotion.py` (pure, tested).
- **Decision value metric**: mean forward N-day return of "buy" signals minus baseline, with bootstrap CI.

## Complexity Tracking
None.
