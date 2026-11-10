# Tasks: Backtest and Goal Projection

Depends on 002, 003 (domain engine, costs, fills), 006. Tests first.

## Phase 1: Setup
- [ ] T001 Migration for tables in data-model.md

## Phase 2: Foundational
- [ ] T002 [P] Tests: XIRR, projection formula (values in research.md), metrics on synthetic series
- [ ] T003 `domain/backtest/metrics.py`, `projection.py`

## Phase 3: US3 Projection (P1, quick win)
- [ ] T004 [US3] `/projections` endpoint + required-CAGR bisection
- [ ] T005 [US3] Goal Projection page (design.md 5.8)

## Phase 4: US1 Backtest (P1)
- [ ] T006 [P] [US1] Parity test: simulator decisions == 003 `evaluate_day` on same inputs
- [ ] T007 [US1] `simulator.py` with fake clock, price source, decision-price proxy
- [ ] T008 [US1] `benchmarks.py` (daily, fixed-day, lump-sum, equal-weight hold)
- [ ] T009 [US1] Background `run_backtest` job + endpoints
- [ ] T010 [US1] Backtests page: config panel, equity curves, comparison table, heatmap

## Phase 5: US2 Sweeps (P2) / US4 Attribution (P2)
- [ ] T011 [US2] `run_sweep` with train/test split and degradation warning
- [ ] T012 [US4] `attribution.py` ladder with block bootstrap CI

## Phase 6: US5 Reality check (P3) and Polish
- [ ] T013 [US5] Rolling 10y SIP XIRR distribution endpoint and UI strip
- [ ] T014 Optional ML-gating replay (FR-010) using 004 walk-forward predictions
- [ ] T015 Performance check SC-001; disclaimers on all result screens
