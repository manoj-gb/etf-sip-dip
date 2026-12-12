# Quickstart: SIP Engine (target)

1. Stack up (001); ETF data loaded (002).
2. Create plan: budget 40,000; allocations e.g. three ETFs 40/30/30; `POST /api/v1/plans` then `/activate`.
3. Preview: `POST /api/v1/plans/{id}/preview` shows what today's decision would be.
4. Simulate a window: in paper mode set `broker.active=paper`, run job `decision_window` via `POST /api/v1/jobs/decision_window/run` (`sip_decide` is an alias).
5. Inspect Journal page: decision, rules, orders, fills, charges; click Replay -> MATCH.
6. Check Ledger invariant status at `/api/v1/ledger/cash`.
7. Change `schedule.decision_window_start` and `dip_rules.min_drop_pct` in Settings; confirm next day's decision reflects them (config version shown).
8. Tests: `pytest backend/tests/unit/sip` (worked examples E1-E5, hypothesis invariants).
