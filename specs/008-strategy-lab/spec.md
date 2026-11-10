# Feature Specification: Strategy Lab (spec only, build later)

**Feature Branch**: `008-strategy-lab` | **Created**: 2026-11-10 | **Status**: Draft (not scheduled for implementation)

**Input**: After the ETF base reaches the unlock threshold and collateral is available (007), run rule-based intraday and options strategies (Algorooms-style no-code builder) with strict daily risk limits, honest backtests with costs, paper deployment, and a gate before live. Example target: daily loss cap 1%, profit target 3%, trade on ~20 days/month.

## User Scenarios & Testing

### User Story 1 - Strategy catalogue and templates (P1)
Browse parameterised templates (see Catalogue) and clone one into the builder.
**Independent Test**: Clone "9:20 short straddle"; builder shows legs, entry time, SL/target prefilled.
**Acceptance**: 1. **Given** a template, **Then** all parameters editable with validation and units. 2. **Given** an invalid combination (e.g., target below stop with inverted sign), **Then** builder blocks save with a reason.

### User Story 2 - Guided block builder (P1)
Blocks: Instrument & lots -> Entry (time and/or indicator conditions) -> Legs (CE/PE, buy/sell, expiry, strike by ATM+-N, delta, or premium) -> Exits (per-leg and combined SL/target, trailing SL, profit lock, time exit, re-entry) -> Risk (limits). Advanced drawer for expressions.
**Acceptance**: **Given** a configured strategy, **Then** a plain-language summary and a JSON definition are produced and versioned.

### User Story 3 - Backtest scorecard (P1)
Backtest on >= 3 years of data with real costs and slippage. Scorecard: win rate, average win, average loss, **expectancy**, profit factor, max drawdown, Sharpe, longest losing streak, worst day, monthly returns table, Monte Carlo risk of ruin, comparison with previous run and a benchmark.
**Acceptance**: 1. **Given** a run, **Then** expectancy = win_rate x avg_win - loss_rate x avg_loss - avg_cost_per_trade is shown with a CI. 2. **Given** results, **Then** daily-pnl distribution and "net winning days per 20-day month" view are shown.

### User Story 4 - Risk engine (P1)
Per-trade risk <= X% of capital; daily stop (default -1%) and daily target (default +3%) lock; weekly/monthly drawdown halts; max trades/day; no new entries after time; square-off by time; event blackout dates; margin preflight; collateral usage limit (007); kill switch.
**Acceptance**: 1. **Given** daily P&L reaches -1%, **Then** all open positions are squared off and new entries blocked for the day, event audited. 2. **Given** target +3% reached, **Then** profit lock closes or trails per config. 3. **Given** weekly drawdown breach, **Then** strategies pause until manual resume.

### User Story 5 - Paper deployment and validation gate (P1)
Deploy to paper; a strategy may go live only if: backtest expectancy > 0 after costs with sample >= `min_trades`; out-of-sample check passed; paper period >= `paper_days` with live-paper metrics inside tolerance band of backtest; and live checklist green.
**Acceptance**: **Given** any unmet condition, **Then** "Deploy live" is disabled with the unmet condition listed.

### User Story 6 - Portfolio of strategies (P2)
Combine strategies; show correlation, combined equity, drawdown, consistency (share of winning days).

### User Story 7 - Execution log (P2)
For each evaluation tick: conditions evaluated, values, decision, why an order did or did not trigger.

### User Story 8 - ML regime filter (P3)
Use 004 `ModelPort` models (trend/range/high-vol classifier) to enable/disable strategy templates by regime.

### Edge Cases
- Gaps, circuit limits, illiquid strikes (wide spreads): max spread filter; limit-order protection.
- Expiry-day gamma risk: expiry-day rules and blackout options.
- Partial fills on multi-leg orders: leg-sequencing (buy hedge first), rollback on failure.
- Broker/data outage mid-position: fail-safe square-off attempt, alerts.
- Strategy changes while deployed: version pinned; changes require re-validation.
- Lot size/exchange rule changes: instrument master refresh and warnings.

## Requirements
- **FR-001**: Strategy definition schema (versioned JSON) and builder UI.
- **FR-002**: Catalogue templates listed below; user-created strategies.
- **FR-003**: Event-driven backtester for intraday bars (1-minute) and options (option-chain history); costs and slippage included; no look-ahead.
- **FR-004**: Scorecard metrics and Monte Carlo risk of ruin.
- **FR-005**: Risk engine as a domain service called before every order and on every P&L tick.
- **FR-006**: Paper executor sharing the `BrokerPort`; live via same port only after gate.
- **FR-007**: Unlock gating: holdings >= `unlock_holdings_inr` and 007 collateral limits.
- **FR-008**: Execution log and full audit.
- **FR-009**: All thresholds configurable (`strategy_lab` group).
- **FR-010**: Strategy portfolio analytics.
- **FR-011**: STT/option charges model (options sell side STT, exchange, SEBI, stamp, GST, brokerage Rs 20/order) in cost schedule.
- **FR-012**: Data requirement: historical 1-min and option data source TBD (Dhan Data API Rs 499/month or free provider); decision recorded in an ADR before build.

### Key Entities
Strategy definition, Strategy version, Deployment, Backtest run, Trade, Risk event, Execution log entry, Strategy portfolio.

## Success Criteria
- **SC-001**: No order can be placed that violates a configured risk limit (property tests on risk engine).
- **SC-002**: Backtest results are reproducible and use the same strategy engine as paper.
- **SC-003**: A strategy cannot reach live without the validation gate (audited).
- **SC-004**: Daily loss cap executes within configured latency (square-off start under 5 s from breach in paper simulation).

## Assumptions
- Intraday/options trading carries high risk of loss; most retail participants lose money, so the default posture is validation-first, tiny size, and capped losses. The platform provides no return guarantee.
- Not built until the SIP engine has run in paper and live successfully.
- Regulatory: algo orders via API need static IP and are tagged as algo orders; compliance duties are owner's.
