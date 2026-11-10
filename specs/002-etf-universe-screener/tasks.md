# Tasks: ETF Universe and Screener

Depends on 001 (config, scheduler, ports, DB) and 006 (components).

## Phase 1: Setup
- [ ] T001 Migration for tables in data-model.md
- [ ] T002 [P] Metric registry seed in `backend/app/domain/etf/registry.py`

## Phase 2: Foundational
- [ ] T003 [P] Tests first: metric formulas with golden fixtures in `tests/unit/etf/`
- [ ] T004 `domain/etf/metrics.py` pure functions
- [ ] T005 [P] Adapters: NSE ETF list, bhavcopy, AMFI, niftyindices, broker instruments (with recorded-response contract tests)

## Phase 3: US5 Ingestion (P2, needed first for data)
- [ ] T006 [US5] `ingest_eod` + `refresh_universe` jobs registered with scheduler keys `eod_data`
- [ ] T007 [US5] Stale detection, alerts, `ingest_runs` API

## Phase 4: US1 Screening (P1)
- [ ] T008 [P] [US1] Tests: filter/sort/pagination/unknown metric
- [ ] T009 [US1] `compute_metrics` job and `etf_metrics_latest` view
- [ ] T010 [US1] `screener_query` and `/etfs` + `/etfs/metrics` endpoints
- [ ] T011 [US1] Screener page: FilterBar, DataTable, presets (design.md 5.2)

## Phase 5: US2 Detail (P1)
- [ ] T012 [US2] `/etfs/{symbol}`, `/bars`, `/tracking` endpoints
- [ ] T013 [US2] ETF detail page (design.md 5.3)

## Phase 6: US3 Compare/basket (P1)
- [ ] T014 [US3] `/etfs/compare`, add-to-basket handoff to SIP Plan draft

## Phase 7: US4 Saved screens (P2)
- [ ] T015 [US4] `/screens` CRUD, presets seed, CSV export

## Phase 8: Polish
- [ ] T016 Performance check SC-001; metric accuracy check SC-002
