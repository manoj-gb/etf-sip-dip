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
Inputs: monthly amount, years, assumed CAGR (several scenarios), optional step-up %/year. Output: pre-tax and after-tax corpus curves, a table, and the CAGR required for a target corpus.
**Acceptance**: **Given** Rs 20,000/month, 10 years, no step-up, contributions at month end: pre-tax corpus is 12% -> about Rs 44.4 lakh; 18% -> about Rs 61.0 lakh; 25% -> about Rs 88.6 lakh; 40% -> about Rs 1.96 crore (monthly compounding at the effective monthly rate). Rs 3 crore pre-tax requires 48.2% CAGR (48.15% before rounding). The same 12% case, redeemed in full at the horizon, is about Rs 41.9 lakh after the v1 tax estimate (research.md).

### User Story 4 - Component attribution (P2)
Decompose backtest outperformance into: low-cost vs reference fund, small/mid-cap tilt, dip timing, and (later) leverage, using sequential benchmark ladders.
**Acceptance**: Table shows incremental XIRR contribution of each step with confidence interval from block bootstrap.

### User Story 5 - Reality check on assumptions (P3)
Show historical rolling-10-year SIP XIRR distribution for the chosen ETFs/indices (min, median, max) next to the user's assumed CAGR.

### Edge Cases
- ETF has shorter history than requested: the window is truncated and that truncation is shown. An index proxy may extend history only when `backtest.index_proxy_enabled` is on (default off). When it is used, the proxy symbol and window are stored on the run and the result is flagged.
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
- **FR-010**: Optional ML-gating replay: when `include_ml_gating_model` is set, stored walk-forward predictions for that model are votes on their own `as_of` date. A later prediction cannot change an earlier day. The outcome label is not read. The run stores the gated path as `ml_gated` beside the ungated dip SIP.
- **FR-011**: Tunable backtest values live in the `backtest` config group: degradation warning, bootstrap block length and sample count, decision-price blend, projection CAGR scenarios, rolling window, attribution reference, index-proxy switch, and tax rates, exemption, holding months and cess. Domain code reads config. Defaults are in `docs/architecture/config-reference.md`.
- **FR-012**: A run stores the resolved cost schedule (rates and effective dates), the seed, and a `data_hash` of the price series used. The same snapshot, seed and data hash produce the same result.
- **FR-013**: Creating a run, finishing it (`done` or `failed`), and saving a projection append an `audit_events` row (spec 001) with the config version and an inputs snapshot. Stored results are insert-only.
- **FR-014**: Attribution step 1 is a plain SIP in a configurable reference series. The default is Nifty 50 (`backtest.attribution_reference: nifty50`).
- **FR-015**: Projections show the pre-tax corpus and a simple after-tax corpus. The estimate assumes one full redemption at the horizon of an equity-oriented ETF (STT paid). A contribution held more than 12 months is LTCG; otherwise it is STCG. The annual exemption applies once to LTCG, then health and education cess. Surcharge is excluded. Rates and the exemption are config, not literals. The screen states these limits. The pre-tax acceptance figures stay the formula check.

### Key Entities
Backtest run, Benchmark result, Sweep, Projection scenario, Attribution step.

## Success Criteria
- **SC-001**: Backtest of 3 ETFs x 10 years completes in under 30 s.
- **SC-002**: XIRR matches an independent spreadsheet calculation within 0.01 pp on the test fixtures.
- **SC-003**: The backtest and live paper engine produce identical decisions for the same inputs (parity test).
- **SC-004**: Every result screen states the decision-price proxy and data window used. Projection screens also state that the after-tax figure excludes surcharge and assumes the LTCG exemption is otherwise unused.
- **SC-005**: The 12% projection fixture matches research.md on pre-tax corpus and after-tax corpus within Rs 1.

## Assumptions
- Free history is daily; intraday 15:00 history is unavailable for older periods.
- Past performance does not imply future returns; the UI states this next to projections.
- Projections are not tax advice. v1 shows the FR-015 estimate beside the pre-tax corpus. Surcharge, other income, and any other use of the Rs 1.25 lakh LTCG exemption in that year are out of scope. The estimate assumes the exemption is otherwise unused.
