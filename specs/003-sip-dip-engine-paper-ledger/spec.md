# Feature Specification: SIP Dip Engine and Paper Ledger

**Feature Branch**: `003-sip-dip-engine-paper-ledger` | **Created**: 2026-11-10 | **Status**: Draft

**Input**: Monthly ETF SIP (example Rs 30k-40k) over a basket (e.g., Nifty Smallcap, a second small/microcap, Nifty Midcap). Each trading day 15-30 minutes before close the system checks for a dip; money accrues daily, is held as carry on up days, and is deployed on a down day all at once, split across ETFs. Paper trading now; same code path goes live later. Everything logged.

## User Scenarios & Testing

### User Story 1 - Buy the dip with carry-forward (P1)
**Why**: Core product value.
**Independent Test**: Feed 4 days of fake quotes (3 up, 1 down); budget 40,000, 20 trading days, weights 40/30/30, `scope=basket_avg`; day 4 yields orders of 3,200 / 2,400 / 2,400 (rounded to whole units, remainder to carry).
**Acceptance**:
1. **Given** quota 2,000/day and three consecutive up days, **When** each decision runs, **Then** each is SKIP, carry shows 2,000, 4,000, 6,000.
2. **Given** carry 6,000 and a down day, **When** evaluated, **Then** carry becomes 8,000 and is fully deployed split by weights; carry after = rounding remainder.
3. **Given** `scope=per_etf`, **When** only ETF A is down, **Then** only A's bucket is deployed; B and C buckets keep accumulating.
4. **Given** the month's last N trading days (config) and carry > 0 with no dip, **Then** the carry is force-deployed and the decision is marked FORCED.

### User Story 2 - Graded dips (P2)
Larger drops can pull forward future quota within the monthly budget.
**Acceptance**: **Given** tier {drop>=2, pull_forward 0.5} and a 2.3% drop with 10 trading days left, **Then** up to 50% of the not-yet-accrued remaining budget is added to carry and deployed; the month's total deployed never exceeds the monthly budget; remaining daily quota is recomputed.

### User Story 3 - Complete audit and replay (P1)
Every decision stores inputs, rule-by-rule results, model votes, allocation, orders, fills, charges, config version.
**Independent Test**: Replay any decision from its snapshot; output equals stored result.
**Acceptance**: 1. **Given** a decision id, **When** replayed, **Then** result is MATCH. 2. **Given** a skipped day, **Then** a decision row with reasons exists (no silent skips).

### User Story 4 - Paper execution with realistic fills and costs (P1)
**Acceptance**: 1. Orders fill per the paper fill model; unfilled limit orders cancel at cutoff and their money returns to carry. 2. Each fill has itemised charges (brokerage, STT, stamp, exchange, SEBI, GST, DP on sells) from the selected cost schedule. 3. Lots recorded FIFO.

### User Story 5 - Ledger and holdings (P1)
Orders, fills, lots, holdings (units, avg cost, P&L, XIRR), cash ledger, charges queryable with CSV export.
**Acceptance**: cash ledger reconciles: sum(quota credits) - sum(deployments) - charges = carry + uninvested remainder, at all times (invariant).

### User Story 6 - Plan management (P2)
Create/update plan (budget, basket, dip rules) with draft/diff/save; changes take effect from the next trading day.

### User Story 7 - Safe path to live (P3, specified now)
Same engine, `BrokerPort` swapped to Dhan once the live checklist is green; kill switch, per-day caps enforced by `GuardedBroker`.

### Edge Cases
- No fresh quote for an ETF: that ETF is skipped and logged (`NO_FRESH_QUOTE`); under `basket_avg` the decision uses available ETFs only if >= `min_quotes` (config) else the whole day is SKIP_DATA and carry rolls.
- Holiday or half day: no accrual; special-session close from calendar shifts windows relative to close if `schedule` uses `close_minus_n` form.
- Mid-month budget change: quota recomputed from remaining budget and remaining days.
- Price above limit/circuit: unfilled order, reprice attempts, then cancel.
- Premium to iNAV above cap: ETF excluded for the day (reason logged).
- ETF suspended/delisted: excluded; its target weight redistributed pro rata with an alert.
- Duplicate trigger (restart/manual): idempotent per (plan, trading_date); second run returns existing decision.
- Month rollover with unspent carry: governed by `rollover_unspent_month_end`.
- Order partially filled: remainder cancelled at cutoff; unspent returns to carry.

## Requirements
- **FR-001**: Daily quota per `quota_mode` from monthly budget and the calendar's trading days; recomputed on mid-month changes.
- **FR-002**: Carry accounting (per-ETF buckets under `per_etf`, single pool otherwise) with the invariant above.
- **FR-003**: Dip rules per `config-reference.md#dip_rules` (reference price, min drop, scope, premium cap, tiers, caps, force-deploy, min order, freshness).
- **FR-004**: Allocation by target weights with tilt toward underweight ETFs, bounds, tolerance band.
- **FR-005**: Whole-unit sizing; remainder to carry; min order value.
- **FR-006**: ML vote consumption: shadow = log only; gating = may reduce/block per `ml` config; never blocks FORCED month-end deployment.
- **FR-007**: Order placement through `GuardedBroker` -> `BrokerPort`; limit orders with offset; reprice and cancel per config.
- **FR-008**: Paper fill model and cost model (shared with backtests in 005).
- **FR-009**: Persist decision with inputs snapshot and replay service.
- **FR-010**: Scheduler jobs (pre_check, decide, reconcile) using times from config; idempotent.
- **FR-011**: Ledger, lots (FIFO), holdings, XIRR, charges, CSV export.
- **FR-012**: Notifications on decision, order, fill, error.
- **FR-013**: Plan CRUD with versioning tied to config version.
- **FR-014**: Manual override: user may "skip today" or "force buy now" (audited, paper only unless live checklist green).

### Key Entities
Plan, Allocation, Daily decision, Order, Fill, Charge, Lot, Holding, Cash ledger entry, Carry bucket.

## Success Criteria
- **SC-001**: For 100% of decision days there is exactly one persisted decision with reason codes.
- **SC-002**: Replay MATCH rate 100% across a 12-month simulated run.
- **SC-003**: Cash invariant holds after every ledger write (property test with random sequences).
- **SC-004**: Month total deployed never exceeds budget (property test).
- **SC-005**: Decision-to-orders latency under 5 s from window start.

## Assumptions
- Basket ETFs chosen from spec 002 (user selects; no hardcoded symbols). The plan rows (`sip_plans`, `plan_allocations`) are the source of truth. `basket_draft` seeds a new draft. `basket` in config holds default bounds, tilt, and tolerance only.
- CNC delivery, long-only, no leverage in this feature.
- Quotes at decision time come from `MarketDataPort`; paper broker fills against those quotes.
- Tax lot reporting FIFO; full tax computation out of scope.
