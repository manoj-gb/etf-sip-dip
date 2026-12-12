# Implementation Plan: Backtest and Goal Projection

**Branch**: `005-backtest-projection` | **Spec**: [spec.md](spec.md)

## Summary
A simulator that replays calendar days through the same pure `evaluate_day`, paper fill model and cost model; benchmark runners; sweep and attribution runners; projection calculator; UI.

## Technical Context
**Language**: Python 3.12 | **Dependencies**: numpy, pandas, scipy (XIRR via brentq), joblib (parallel sweeps) | **Storage**: PostgreSQL (run configs/results jsonb) | **Testing**: pytest with synthetic series fixtures, parity tests against 003 | **Performance**: vectorise price lookups; sweeps in worker pool | **Scale**: ~10 years x <=10 ETFs

## Constitution Check
VI costs exact per schedule; IV synthetic-fixture tests first; V sweeps use out-of-sample split; one implementation of rules shared with 003. PASS.

## Project Structure
```text
backend/app/
  domain/backtest/ simulator.py, benchmarks.py, metrics.py, attribution.py, projection.py
  application/backtest/ run_backtest.py, run_sweep.py
  api/routers/backtests.py, projections.py
frontend/src/pages/backtests/, pages/goal-projection/
```

## Key Decisions
- `Simulator(clock, price_source, config)` drives `evaluate_day` day by day with `ClockPort` fake; no network in simulation.
- Decision-price proxy interface `DecisionPriceProxy` (close, open_close_blend(x), intraday if available). `x` is `backtest.open_close_blend`.
- A run snapshots the resolved cost schedule (rates and effective dates), not only `cost_schedule_id`, plus the seed and a `data_hash` of the prices used.
- Attribution ladder: (1) plain SIP in `backtest.attribution_reference` (default `nifty50`) -> (2) same SIP in chosen low-cost ETFs -> (3) plain SIP in small/mid basket -> (4) dip-SIP rules. Each step's incremental XIRR with block-bootstrap CI. Block length and sample count come from config.
- Index proxy for a short ETF history is off unless `backtest.index_proxy_enabled` is on. Use is stored and flagged.
- Projection: `FV = P * ((1+r_m)^n - 1)/r_m` with `r_m = (1+CAGR)^(1/12)-1`; step-up applied annually; required CAGR by bisection. Beside it, an after-tax corpus: each month-end contribution is redeemed at the horizon; holding more than `tax.ltcg_holding_months` is LTCG, else STCG; one exemption on LTCG; then cess. No surcharge. Rates live in config. Pre-tax figures stay the formula check. Rs 3 crore pre-tax needs 48.15% CAGR (shown as 48.2%).
- Results are insert-only and stored with the config snapshot. Run create and finish, and a saved projection, append `audit_events`.
- Config group `backtest` (wired by T017; contract in config-reference.md): `decision_price_proxy`, `open_close_blend`, `degradation_warn_pp`, `bootstrap_block_days`, `bootstrap_samples`, `bootstrap_seed`, `projection_cagr_scenarios`, `rolling_window_years`, `attribution_reference`, `index_proxy_enabled`, and nested `tax` (`stcg_rate`, `ltcg_rate`, `ltcg_exemption_inr`, `ltcg_holding_months`, `cess_rate`).
- FR-010 replays stored spec 004 predictions as same-day gating votes when `include_ml_gating_model` is set. The result strategy is `ml_gated`.

## Complexity Tracking
None.
