# Quickstart: ML Lab (target)

1. Stack up with 2+ years of ETF bars (002).
2. Set `TYPESAFE_API_KEY` in `.env` if using Jev (optional); `ml.jev_daily_call_budget` limits calls.
3. `POST /api/v1/ml/runs` `{"kind":"walk_forward","models":["logreg","hgb","xgb","lgbm","ensemble","jev"]}`.
4. Open Model Lab: leaderboard with accuracy, precision, recall, F1, AUC, Brier; select a model for confusion matrix and calibration.
5. Leave models in shadow; after predictions resolve, check live_30d metrics.
6. `GET /api/v1/ml/models/hgb/eligibility` explains whether Promote is allowed.
7. Tests: `pytest backend/tests/unit/ml` including leakage tests and metric golden values.
