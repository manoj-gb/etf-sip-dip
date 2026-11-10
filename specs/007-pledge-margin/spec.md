# Feature Specification: Pledge and Collateral Margin (spec only, build later)

**Feature Branch**: `007-pledge-margin` | **Created**: 2026-11-10 | **Status**: Draft (not scheduled for implementation)

**Input**: When ETF holdings reach a threshold (default Rs 3 lakh), pledge them with the broker to obtain collateral margin that funds the Strategy Lab (008), while only using a safe fraction.

## User Scenarios & Testing

### User Story 1 - See collateral capacity (P1)
Show, per ETF holding, broker haircut, pledgeable quantity, collateral value, and total collateral margin.
**Independent Test**: With fixture holdings and haircuts, capacity equals sum(qty x price x (1 - haircut)).
**Acceptance**: 1. **Given** holdings and haircuts, **Then** collateral per ETF and total are displayed with as-of time. 2. **Given** stale haircut data, **Then** a warning is shown.

### User Story 2 - Pledge and unpledge with preview (P1)
Select ETFs and quantities; preview fee (per ISIN, plus GST) and resulting margin; confirm; track status.
**Acceptance**: 1. **Given** pledge request, **Then** fee projection uses the broker's pledge fee schedule (e.g., Dhan Rs 15 + GST per ISIN, both directions). 2. **Given** broker rejects, **Then** status and reason shown and audited.

### User Story 3 - Safe usage limits (P1)
Only `strategy_lab.collateral_use_fraction` (default 50%) of collateral margin is available to strategies; alerts at configurable utilisation levels; auto-halt of new entries above a hard limit.
**Acceptance**: 1. **Given** utilisation >= warn level, **Then** notification. 2. **Given** utilisation >= hard limit, **Then** Strategy Lab refuses new orders.

### User Story 4 - 50:50 rule awareness (P2)
Derivatives margin requires at least 50% cash component; system shows cash vs collateral split and projected interest on shortfall (e.g., 0.0438%/day at Dhan).
**Acceptance**: **Given** margin requirement R and cash C, **Then** shortfall = max(0, 0.5R - C) and daily interest shown.

### User Story 5 - Protect the SIP (P2)
Pledged units still count in holdings; SIP continues; units pledged cannot be sold by any process while pledged; margin-call scenario simulation shows ETF price drop that triggers shortfall.

### Edge Cases
- Haircut changes overnight; ETF falls out of approved list; corporate action; pledge spanning T+1 settlement; unpledge blocked by open positions.
- Monthly SIP buys add new pledgeable units: optional auto-pledge rule (off by default).

## Requirements
- **FR-001**: `CollateralPort` (get haircuts, pledge, unpledge, status) with Dhan adapter first; Paper adapter for simulation.
- **FR-002**: Capacity and utilisation computations in domain layer.
- **FR-003**: Fee schedule stored per broker (`broker_cost_schedules.pledge_fee_paise`).
- **FR-004**: Unlock condition: holdings value >= `strategy_lab.unlock_holdings_inr`.
- **FR-005**: Limits and alerts configurable; hard limit enforced in risk engine (008).
- **FR-006**: Full audit of pledge actions and broker responses.
- **FR-007**: Stress test: show margin shortfall at -10/-20/-30% ETF drops.

### Key Entities
Collateral position, Haircut, Pledge request, Margin snapshot, Utilisation alert.

## Success Criteria
- **SC-001**: Capacity matches broker-reported margin within 1% on test snapshots.
- **SC-002**: No strategy order can exceed the configured usable collateral (tested).
- **SC-003**: Every pledge/unpledge has an audit trail and fee record.

## Assumptions
- Broker exposes pledge APIs (Dhan documents pledge via API/edis flows; to verify at implementation time; otherwise pledging is manual with the app tracking it).
- Pledging requires CDSL/depository authorisation (TPIN/OTP) which may not be automatable; flow may need a manual confirmation step.
