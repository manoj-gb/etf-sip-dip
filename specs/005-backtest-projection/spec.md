# Feature Specification: Backtest and Goal Projection

**Feature Branch**: `005-backtest-projection` | **Created**: 2026-11-10 | **Status**: Draft

**Input**: Measure honestly what the dip-SIP adds over a plain SIP, with exact Indian costs, and project long-term corpus for chosen monthly amounts and return assumptions.

## User Scenarios & Testing

### User Story 1 - Backtest dip-SIP vs benchmarks (P1)
Run the exact `evaluate_day` rules (spec 003) over history for chosen ETFs, dates, budget, rules and broker cost schedule; compare with plain daily SIP, monthly lump-sum on a fixed day, and buy-and-hold lump sum.
**Independent Test**: With a synthetic price series where the answer is known (e.g., V-shaped prices), results match hand-computed XIRR and average cost.
**Acceptance**: 1. **Given** config and dates, **Then** results show XIRR, total invested, final value, average cost per ETF, max drawdown of portfolio value, idle-cash days, charges paid, number of buy days. 2. **Given** identical inputs and seed, **Then** results are identical (deterministic). 3. **Given** a rule change, **Then** a new run is stored and comparable to previous runs.

### User Story 2 - Parameter sweeps (P2)
Sweep dip rule parameters (reference price, min drop, scope, force-deploy days, tiers) and show a results grid with out-of-sample split to avoid overfitting.
**Acceptance**: Sweep results mark in-sample vs out-of-sample periods; best in-sample setting is shown with its out-of-sample score and a warning if degradation exceeds a threshold.

### User Story 3 - Goal projection (P1)
Inputs: monthly amount, years, assumed CAGR (several scenarios), optional step-up %/year. Output: corpus curves, table, and required CAGR for a target corpus.
**Acceptance**: **Given** Rs 20,000/month, 10 years: 12% -> about Rs 44.4 lakh; 18% -> about Rs 61.0 lakh; 25% -> about Rs 88.6 lakh; 40% -> about Rs 1.96 crore (monthly compounding at the effective monthly rate, contributions at month end). Rs 3 crore requires about 48% CAGR.

### User Story 4 - Component attribution (P2)
Decompose backtest outperformance into: low-cost vs reference fund, small/mid-cap tilt, dip timing, and (later) leverage, using sequential benchmark ladders.
**Acceptance**: Table shows incremental XIRR contribution of each step with confidence interval from block bootstrap.

### User Story 5 - Reality check on assumptions (P3)
Show historical rolling-10-year SIP XIRR distribution for the chosen ETFs/indices (min, median, max) next to the user's assumed CAGR.

### Edge Cases
- ETF has shorter history than requested: truncated window shown prominently, or index proxy used if enabled (flagged).
- Survivorship: only currently listed ETFs by default; flagged.
- Unfilled orders in backtest: same paper fill model as 003.
- Missing intraday data: the 15:00 decision price approximated by a configurable proxy (e.g., close, or open+X*(close-open)); flagged as approximation; results reported per proxy.
- Costs change over time: schedule by effective date.

## Requirements
- **FR-001**: Reuse `evaluate_day`, cost model and paper fill model from 003 unchanged (single implementation).
- **FR-002**: Benchmarks: plain daily SIP, fixed-day monthly SIP, lump-sum, and equal-weight buy-and-hold.
- **FR-003**: Metrics: XIRR, CAGR, total return, volatility, max drawdown, Sharpe/Sortino, average cost vs average price, idle cash %, charges, buy-days, worst-month.
- **FR-004**: Decision-price proxy configurable; default `close_of_day` with warning until intraday history exists.
- **FR-005**: Sweeps with train/test split and bootstrap CIs.
- **FR-006**: Goal projection formulas per research.md; step-up support.
- **FR-007**: Store runs (config snapshot, results) for comparison; export CSV/PDF-free JSON.
- **FR-008**: Long runs execute as background jobs with progress.
- **FR-009**: UI per design.md 5.8.
- **FR-010**: Optional ML-gating replay: include walk-forward model predictions as votes to test whether gating helped (uses 004 predictions, no look-ahead).

### Key Entities
Backtest run, Benchmark result, Sweep, Projection scenario, Attribution step.

## Success Criteria
- **SC-001**: Backtest of 3 ETFs x 10 years completes in under 30 s.
- **SC-002**: XIRR matches an independent spreadsheet calculation within 0.01 pp on the test fixtures.
- **SC-003**: The backtest and live paper engine produce identical decisions for the same inputs (parity test).
- **SC-004**: Every result screen states the decision-price proxy and data window used.

## Assumptions
- Free history is daily; intraday 15:00 history is unavailable for older periods.
- Past performance does not imply future returns; the UI states this next to projections.
- Tax impact excluded in v1 (shown as pre-tax).
