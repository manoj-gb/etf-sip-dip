# Tasks: Backtest and Goal Projection

Depends on 002, 003 (domain engine, costs, fills), 006. Tests first. T014 replays stored walk-forward predictions as same-day gating votes.

## Phase 1: Foundational tests (no database)
- [x] T002 [P] Tests: XIRR, projection formula (pre-tax values and the 12% after-tax fixture in research.md), metrics on synthetic series
- [x] T003 `domain/backtest/metrics.py`, `projection.py` (pre-tax FV and the FR-015 tax estimate; rates from the `backtest` config group)

## Phase 2: Setup
- [x] T001 Migration for tables in data-model.md (resolved cost schedule, `data_hash`, sweep-cell status, optional `plan_id`)
- [x] T016 Schema guard: the new migration writes `backtest.` on every statement so `backend/tests/unit/test_schema_layout.py` stays green
- [x] T017 Wire the `backtest` group from `docs/architecture/config-reference.md` into the config models and `config/config.yaml`. Domain code reads this group; no new literals

## Phase 3: US3 Projection (P1, quick win)
- [x] T004 [US3] `/projections` endpoint + required-CAGR bisection (pre-tax and after-tax)
- [x] T005 [US3] Goal Projection page (design.md 5.8), pre-tax and after-tax, tax limits stated

## Phase 4: US1 Backtest (P1)
- [x] T007 [US1] `simulator.py` with fake clock, price source, decision-price proxy. Index proxy stays off unless `backtest.index_proxy_enabled` is on
- [x] T006 [US1] Parity test: simulator decisions == 003 `evaluate_day` on the same inputs (after T007; not parallel with it)
- [x] T008 [US1] `benchmarks.py` (daily, fixed-day, lump-sum, equal-weight hold)
- [x] T009 [US1] Background `run_backtest` job + endpoints. Snapshot the resolved cost schedule, seed and `data_hash`. Append `audit_events` on create and on done or failed
- [x] T018 [US1] JSON export of a stored run (config snapshot, metrics, curves). No PDF
- [x] T010 [US1] Backtests page: config panel, equity curves, comparison table, heatmap

## Phase 5: US2 Sweeps (P2) / US4 Attribution (P2)
- [x] T011 [US2] `run_sweep` with train/test split, per-cell status, and a degradation warning from `backtest.degradation_warn_pp`
- [x] T012 [US4] `attribution.py` ladder with block bootstrap CI. Step 1 is a plain SIP in `backtest.attribution_reference` (default `nifty50`)

## Phase 6: US5 Reality check (P3) and Polish
- [x] T013 [US5] Rolling SIP XIRR distribution endpoint and UI strip (window from `backtest.rolling_window_years`, default 10)
- [x] T014 Optional ML-gating replay (FR-010). A named model contributes votes only on the prediction's own as_of date
- [x] T015 Performance check SC-001; disclaimers on all result screens (proxy, data window, tax limits)
