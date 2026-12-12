# Tasks: ML Model Lab

Depends on 001, 002 (data), 003 (decision hook). Tests first.

## Phase 1: Setup
- [x] T001 Migration for tables in data-model.md
- [x] T002 [P] Add deps (numpy, pandas, scikit-learn, xgboost, lightgbm, joblib; shap in the ml-explain extra). Jev posts to the documented System One HTTP API. typesafe-sdk is not imported; tests replay saved responses.

## Phase 2: Foundational
- [x] T003 [P] Tests: feature leakage (shift checks), label construction, metrics golden values
- [x] T004 `domain/ml/features.py`, `labels.py`, `metrics.py`
- [x] T005 [P] `ModelPort` and baselines (always-buy, rule-dip) in `adapters/ml/baselines.py`

## Phase 3: US1 + US3 Evaluation and runs (P1)
- [x] T006 [US3] `build_dataset` (versioned, hashed) and `train` use case with artifacts
- [x] T007 [P] [US1] Tests: walk-forward with embargo; reproducibility with seed
- [x] T008 [US1] `walk_forward.py` + sklearn/boosting/ensemble adapters
- [x] T009 [US1] Leaderboard/metrics endpoints; Model Lab leaderboard UI (design.md 5.7)

## Phase 4: US2 Shadow predictions (P1)
- [x] T010 [US2] `predict_day` hook invoked by sip_decide (shadow: log only)
- [x] T011 [US2] `label_outcomes` job (`schedule.outcome_labelling`) and rolling metrics
- [x] T012 [US2] History charts, confusion matrix, calibration UI

## Phase 5: US4 Jev (P2)
- [x] T013 [P] [US4] Contract tests with recorded Jev responses; failure/budget tests
- [x] T014 [US4] `adapters/ml/jev.py` (pinned version, budget, retries, abstain), usage endpoint

## Phase 6: US5 Promotion (P2)
- [x] T015 [P] [US5] Tests for promotion/demotion rules (pure)
- [x] T016 [US5] `promotion.py`, eligibility/mode endpoints, auto-demotion job, UI buttons with evidence

## Phase 7: US6 Explain (P3) and Polish
- [x] T017 [US6] Permutation importance/SHAP, Jev state view
- [x] T018 Weekly retrain job (`schedule.retrain`); drift (PSI) flags
