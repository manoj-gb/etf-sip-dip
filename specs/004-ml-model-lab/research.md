# Research: ML Model Lab

## What "JEV" is
Jev is TypeSafe AI's "System One" decision model: hosted API (`POST https://api.typesafe.ai/v1/systemone`, `typesafe-sdk`, or OpenRouter `typesafe/jev-1.14`), takes a `state` plus typed questions (`Noul` yes/no probability, `Choice`, `Score`) and returns typed probabilities, not text. It is not trained locally. (Note: the earlier trade agent repo contains no "JEV" component.)

## Evidence on usefulness
- arXiv 2610.33410: Jev 1.13.0 near chance on stock direction (AAPL/BA/CAT mean AUC 0.504, ACC 0.503); better on clear shapes/event types.
- A CSI 500 weekly timing backtest: lower drawdown (-32.1% vs -41.6%) but lower return than buy-and-hold; ML GBM baseline did worst.
- hardnumbers.dev earnings test: 56.1% non-neutral calls (not significant vs chance by pre-registered test).
=> Treat Jev as one candidate among many; shadow first; potential value is as a risk filter, not alpha.

## Features (past-only)
Returns 1/3/5/10/20d; drop today vs prev close and vs VWAP/open; RSI(14); MACD(12,26,9) hist; Bollinger %B(20,2); ATR(14)/price; distance to SMA 10/50/200; 52w position; realised vol 10/20d; volume z-score; premium to iNAV; relative strength vs Nifty 50; India VIX level and change; month-day index; optional FII/DII net flow. All shifted so only data <= t is used.

## Label
`up = close[t+N]/buy_price[t] - 1 > thr`; N default 5, thr 0. Also optional multi-class (down < -thr, flat, up > thr) for Jev Choice.

## Evaluation protocol
Expanding walk-forward, embargo N days to avoid overlapping-label leakage, metrics per fold and pooled, bootstrap CIs, compare against baselines (always-buy: predicts up always; rule-dip: predicts up on dip days). Decision value metric because accuracy alone is misleading with imbalance.

## Decisions
| Topic | Decision | Alternatives |
|---|---|---|
| LSTM/Transformers | Deferred (trade agent ADR-001 also deferred); revisit if tabular models show signal | include now (overfit risk) |
| Calibration | isotonic/Platt in-fold | none |
| Explainability | permutation importance + SHAP for trees | none |
| Storage | joblib artifacts hashed by content | MLflow (extra service; consider later) |
