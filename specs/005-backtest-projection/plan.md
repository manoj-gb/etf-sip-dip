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
- Decision-price proxy interface `DecisionPriceProxy` (close, open_close_blend(x), intraday if available).
- Attribution ladder: (1) benchmark reference (e.g., plain SIP in a typical active/high-cost fund proxy or Nifty 50) -> (2) same SIP in chosen low-cost ETFs -> (3) plain SIP in small/mid basket -> (4) dip-SIP rules. Each step's incremental XIRR with block-bootstrap CI.
- Projection: `FV = P * ((1+r_m)^n - 1)/r_m` with `r_m = (1+CAGR)^(1/12)-1`; step-up applied annually; required CAGR by bisection.
- Results immutable and stored with config snapshot.

## Complexity Tracking
None.
