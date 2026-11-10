# Feature Specification: ML Model Lab

**Feature Branch**: `004-ml-model-lab` | **Created**: 2026-11-10 | **Status**: Draft

**Input**: Train and compare multiple models (gradient boosting family, ensemble, and the Jev decision model) that predict whether buying now beats waiting; show accuracy, precision, recall, F1 and more per model; models start in shadow mode and can be promoted to gate buys only after beating baselines.

## User Scenarios & Testing

### User Story 1 - Compare models on one leaderboard (P1)
**Independent Test**: With 2 years of seeded data, run walk-forward evaluation for all enabled models; leaderboard lists accuracy, precision, recall, F1, ROC-AUC, Brier, sample count per model, plus baselines.
**Acceptance**: 1. **Given** enabled models, **When** evaluation completes, **Then** each has metrics for every fold and in aggregate. 2. **Given** the baselines, **Then** they appear in the same table for comparison.

### User Story 2 - Live shadow predictions and outcomes (P1)
Each decision day every enabled model emits a prediction per ETF; once the horizon passes, an outcome is labelled and live metrics update.
**Acceptance**: 1. **Given** a model in shadow mode, **When** the decision job runs, **Then** predictions are stored and no order is affected. 2. **Given** horizon N elapsed, **When** the labelling job runs, **Then** each prediction has outcome true/false and rolling 30/90-day metrics update.

### User Story 3 - Train and track runs (P1)
Scheduled and manual training with versioned artifacts, data window, parameters, seed, metrics.
**Acceptance**: Re-running with the same data window and seed reproduces identical metrics.

### User Story 4 - Jev integrated safely (P2)
Jev (TypeSafe System One API) is called with a past-only feature state and a Choice question (up/flat/down); response probabilities are stored; model version pinned; request ids logged; failures abstain.
**Acceptance**: 1. **Given** API failure or budget exceeded, **Then** the prediction is `abstain` and the SIP decision proceeds. 2. **Given** the version config, **Then** the response `model` field is stored and mismatch with pinned version raises an alert.

### User Story 5 - Promotion and demotion (P2)
**Acceptance**: 1. **Given** a shadow model beating both baselines on the promotion metric for >= `promotion_min_days` and `min_samples`, **Then** Promote is enabled and shows evidence. 2. **Given** a gating model whose rolling metric falls below baseline for the configured period, **Then** it is auto-demoted to shadow with an alert and audit event.

### User Story 6 - Explain a prediction (P3)
Show top features (SHAP-style or permutation) for tree models; for Jev show input state and returned probabilities.

### Edge Cases
- Class imbalance (up days > down days): report per-class precision/recall, balanced accuracy, and PR-AUC; thresholds configurable.
- Insufficient history for a new ETF: model abstains.
- Data leakage: labels at T+N never used in features at T (enforced by test with shifted-feature checks).
- Concept drift: rolling metrics and PSI feature drift flagged.
- Jev returns near 0.5 probabilities: treated as abstain below confidence margin (config).

## Requirements
- **FR-001**: `ModelPort`: `fit(dataset) -> artifact`, `predict(features) -> Prediction{p_up, label, confidence, abstain, meta}`; models registered in `model_registry`.
- **FR-002**: Feature pipeline (past-only) per research.md; feature set versioned; features stored with each prediction.
- **FR-003**: Label: `up = close[t+N] / buy_price[t] - 1 > label_threshold` (N, threshold configurable).
- **FR-004**: Models: baseline_always, baseline_dip, logistic regression, HistGradientBoosting, XGBoost, LightGBM, stacked ensemble, Jev.
- **FR-005**: Walk-forward expanding-window evaluation with purge/embargo of N days between train and test.
- **FR-006**: Metrics: accuracy, balanced accuracy, precision, recall, F1, ROC-AUC, PR-AUC, Brier, log loss, calibration (reliability bins), confusion matrix; and decision value: average forward return when model says buy vs baseline.
- **FR-007**: Store predictions and outcomes; compute rolling metrics.
- **FR-008**: Modes per model `off|shadow|gating`; promotion/demotion rules per ADR-005.
- **FR-009**: Jev adapter with pinned version, daily call budget, timeout, retries, redaction, cost log.
- **FR-010**: Scheduled retraining (`schedule.retrain`), manual train, artifact registry with hash.
- **FR-011**: UI per design.md 5.7.
- **FR-012**: Gating output consumed by spec 003 through a `ModelVote` interface only.

### Key Entities
Model, Model run, Dataset version, Feature vector, Prediction, Outcome, Metric snapshot, Promotion record.

## Success Criteria
- **SC-001**: 0 look-ahead violations in leakage tests.
- **SC-002**: Retraining with same seed reproduces metrics exactly (tree models).
- **SC-003**: Every prediction made in production is later labelled (>= 99% within 1 day of horizon end).
- **SC-004**: Leaderboard shows all required metrics for every model including baselines.
- **SC-005**: No model reaches gating without meeting the promotion rule (audited).

## Assumptions
- Realistic expectation: most models score near chance on daily direction; the lab exists to prove or disprove value honestly, with baselines.
- Training data from spec 002 bars/indicators; optional India VIX, FII/DII flows if freely available.
- Jev API key supplied by owner; costs small (input tokens only).
