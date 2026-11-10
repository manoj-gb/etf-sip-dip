# Tasks: SIP Dip Engine and Paper Ledger

Depends on 001, 002 (basket/quotes), 006. Tests written first (Constitution IV).

## Phase 1: Setup
- [ ] T001 Migration for tables in data-model.md
- [ ] T002 [P] Seed `broker_cost_schedules` (Dhan, Zerodha, Groww, Angel) from cost-comparison.md

## Phase 2: Foundational domain
- [ ] T003 [P] Tests: charges calculator (golden values), quota, allocation, sizing
- [ ] T004 [P] `domain/costs`, `domain/sip/quota.py`, `allocation.py`, `sizing.py`
- [ ] T005 [P] Tests: `evaluate_day` worked examples E1-E5 and hypothesis properties (monthly cap, non-negative carry, determinism)
- [ ] T006 `domain/sip/evaluate_day.py` + `dip_rules.py` + `carry.py`
- [ ] T007 [P] Tests/impl: ledger (`cash.py`, `lots.py` FIFO, `holdings.py`, `xirr.py`)

## Phase 3: US1 + US3 + US4 Core loop (P1)
- [ ] T008 [US4] `PaperBroker` fill model; contract tests shared with BrokerPort suite
- [ ] T009 [US1] `EvaluateDay` use case: load config/plan/quotes -> decision -> persist snapshot
- [ ] T010 [US4] `PlaceOrders` (via GuardedBroker), reprice, cancel at cutoff; `Reconcile` (fills, charges, lots, cash ledger)
- [ ] T011 [US3] `ReplayService` + endpoint; nightly replay-all job
- [ ] T012 [US1] Scheduler jobs `sip_pre_check`, `sip_decide`, `sip_reconcile` (keys from schedule config)

## Phase 4: US5 Ledger (P1)
- [ ] T013 [US5] Ledger/holdings/lots endpoints, CSV export, invariant check job
- [ ] T014 [US5] Ledger page (design.md 5.6)

## Phase 5: US2 Graded dips (P2) / US6 Plan mgmt (P2)
- [ ] T015 [US2] Tiers + pull-forward in evaluate_day (tests E3)
- [ ] T016 [US6] Plans API, preview, calendar; SIP Plan page and Decision Journal page (5.4, 5.5)

## Phase 6: US7 Live path (P3)
- [ ] T017 [US7] `DhanBroker` adapter against contract tests with recorded responses; live checklist wiring (no live run in this phase)

## Phase 7: Polish
- [ ] T018 Notifications; manual override endpoint; 12-month simulated run for SC-002/003
