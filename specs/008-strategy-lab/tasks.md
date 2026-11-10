# Tasks: Strategy Lab (future; do not start before 003 and 007 are live in paper)

## Phase 1: Foundations
- [ ] T001 ADR: intraday/option data source; migration for data-model.md
- [ ] T002 [P] Tests then `domain/strategy/schema.py` and templates (catalogue in research.md)
- [ ] T003 [P] Tests then `domain/risk/engine.py` + `limits.py` (property tests: no order violates limits)
- [ ] T004 [P] Tests then `domain/risk/gate.py`

## Phase 2: US3 Backtest (P1)
- [ ] T005 Indicators and signal evaluation (no look-ahead tests)
- [ ] T006 Event-driven intraday backtester with costs, slippage, option-chain support
- [ ] T007 Metrics: expectancy+CI, profit factor, streaks, Monte Carlo risk of ruin
- [ ] T008 Scorecard UI and "net winning days per 20" view

## Phase 3: US1 + US2 Catalogue and builder (P1)
- [ ] T009 Template endpoints; block-builder UI with plain-language summary
- [ ] T010 Strategy versioning endpoints

## Phase 4: US4 + US5 Risk and deployment (P1)
- [ ] T011 Tick loop, paper executor via `BrokerPort`, multi-leg sequencing and rollback
- [ ] T012 Daily stop/target lock, halts, square-off, blackout, margin preflight (007)
- [ ] T013 Gate endpoint and deployment flow (paper -> live)

## Phase 5: US6, US7, US8 (P2/P3)
- [ ] T014 Strategy portfolio analytics
- [ ] T015 Execution log capture and UI
- [ ] T016 Regime filter via 004 models
