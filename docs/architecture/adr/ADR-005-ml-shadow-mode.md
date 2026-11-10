# ADR-005: ML starts in shadow mode; promotion requires beating baselines

Status: Accepted

## Context
Published evidence shows near-chance direction accuracy for most models on raw price data, including Jev (AUC ~0.50 on AAPL/BA/CAT in arXiv 2610.33410), with some drawdown-control benefit in one timing backtest.

## Decision
- Modes per model: `off`, `shadow` (log only), `gating` (may block/reduce a buy).
- Every prediction is stored; once the horizon passes, an outcome job labels it. Live metrics: accuracy, precision, recall, F1, ROC-AUC, Brier, calibration.
- Promotion shadow -> gating requires, over `min_days` and `min_samples` (config): beating always-buy and rule-only baselines on a configured metric, with a calibration check. Demotion is automatic when metrics fall below threshold.
- Gating can only reduce or delay deployment of a day's carry, never increase beyond rule limits; the last-days-of-month force-deploy always wins.
- Jev is an external API: pinned model version, request id logged, daily call budget, failure = abstain.
