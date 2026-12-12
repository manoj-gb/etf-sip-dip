# Bugbot review rules: INSIDER (etf-sip-dip)

## Project context
INSIDER is an India-focused ETF platform: an NSE ETF screener (spec 002), a daily dip-aware SIP
engine with an audited paper ledger (spec 003), then ML lab, backtests and platform ops.  <!-- pragma: allowlist secret -->
Stack: Python 3.12, FastAPI, async SQLAlchemy 2 + asyncpg, Alembic, PostgreSQL, an APScheduler
worker, and a plain HTML/JS frontend served by nginx. Execution is paper-only today; live Dhan  <!-- pragma: allowlist secret -->
trading is a later, opt-in phase.
Source of truth, in order: `.specify/memory/constitution.md`, `AGENTS.md`,
`docs/architecture/` (overview, ADRs, config-reference), then `specs/NNN-*/`.
If a PR changes behaviour that a spec describes, the spec or `data-model.md` should be updated in
the same PR. Flag it when it is not.

## Money, metrics and financial math
- Money, prices and rates must be `Decimal` or integer paise, never `float`. Flag any `float(...)`,
  float literals, or `float` division in pricing, metric, cost, allocation or ledger code.
  (`backend/app/domain/money.py` and `backend/app/domain/etf/metrics.py` reject floats on purpose.)
- Rounding must be explicit (`ROUND_HALF_UP`, quantize to paise or 6 dp), as in the existing helpers.
- Metric formulas stay centralised in `backend/app/domain/etf/metrics.py` and must follow
  `specs/002-etf-universe-screener/research.md`: 252 sessions, volatility on log returns,
  Sharpe/beta/tracking error on simple returns, sample stdev, Sortino downside deviation divided by
  every session in the window. Flag duplicated or divergent formula copies elsewhere.
- A missing metric is `null` plus a reason (`insufficient_history`, `undefined`, `missing_index`,
  `missing_inav`, `missing_fundamentals`), never 0. Every metric carries `as_of` and `source`.
- Adjusted close is used for returns. Ingest currently stores `adj_close = close`; flag changes that
  assume split/corporate-action adjustment already happened.
- Costs (brokerage, STT, stamp, exchange, SEBI, GST, DP) come from `broker_cost_schedules`, not
  literals, and apply to every simulated or real trade.

## Dates, time and calendar
- Store timestamps as UTC (`timestamptz`); schedules, "today" and trading dates are IST
  (`Asia/Kolkata` in defaults). Use the injected clock (`backend/app/core/clock.py`: `now_utc`,  <!-- pragma: allowlist secret -->
  `today_ist`), never
  `datetime.now()` or `date.today()` directly, so tests and replays can control time.
- Flag naive datetimes, or mixing UTC dates with IST trading dates near midnight IST.
- Trading days come from the NSE calendar plus `holiday_overrides` and `special_sessions`
  (`backend/app/domain/calendar.py`). Flag code that treats every weekday as a trading day.
- Source-file dates go through `backend/app/adapters/etf/dates.py` (locale-independent month names).

## Domain purity and architecture
- `backend/app/domain/` must stay pure: no network, DB, file I/O, clock or randomness. Dependencies
  come in through ports.
- Hexagonal layers: api/worker -> application -> domain; adapters implement ports. Modules must not
  read another module's tables directly; reads go through query services.
- No new service, datastore or cache (e.g. Redis) without a written justification in the plan.
- Tunable values (times, thresholds, weights, limits, providers, URLs, benchmark, risk-free rate)
  belong in typed config (`config/config.yaml`, `docs/architecture/config-reference.md`), not
  literals in code.

## PostgreSQL, SQL and migrations
- Use SQLAlchemy expressions or bound parameters. Flag SQL built with f-strings, `%` or `+`
  from request input. Screener filter/sort metric names must be validated against the registry
  (`backend/app/domain/etf/registry.py`), never interpolated into SQL.
- Schema changes go through a new Alembic migration with a working `downgrade()`. CI runs
  upgrade -> downgrade -> upgrade on Postgres 16. Flag edits to already-applied migrations.
- Ingest must stay idempotent: upserts on the natural keys (`(etf_id, trading_date)` etc.) and a
  rerun for the same date must not duplicate rows. Multi-step writes that must succeed together
  should be one transaction.
- `audit_events` is append-only (DB trigger rejects UPDATE/DELETE). Flag any code or migration that
  updates, deletes or weakens that.
- Watch for N+1 or full-table loads on growing tables (`etf_daily_bars`, snapshots) and for queries
  that filter/sort without a supporting key or index. Screener responses target < 300 ms.
- If the PR branch includes ADR-007 (schema per feature): new tables, types, views and functions
  live in `app`, `etf`, `sip`, `ml`, `backtest`, `margin` or `strategy`; migrations spell out the
  schema; FKs only point `sip -> etf -> app` (and later features toward those); table names are
  unique across schemas; nothing new goes in `public` except `alembic_version`.

## External data and resilience
- Every external call (brokers, NSE/AMFI/index data, Jev, notifiers) needs a timeout, bounded
  retries with backoff only for safe calls, rate limiting and a defined failure path (ADR-006).
  On stale data or failure: skip, record and alert; never guess or substitute a price.
- Ingest failures must be recorded in `ingest_runs` and keep previous data. Flag swallowed
  exceptions that hide a failed refresh from the user or alerts.
- niftyindices.com forbids automated collection without consent: the adapter only parses saved
  files. Flag any code that calls niftyindices.com over the network.
- Parse untrusted files defensively (encoding, zip contents, missing columns, `-`/blank numbers).

## Trading safety
- All orders go through `GuardedBroker` (`backend/app/adapters/broker/guarded.py`) -> `BrokerPort`.
  Flag any path that calls a broker adapter
  directly or bypasses the kill switch, live checklist, mode or daily caps.
- Flag anything that enables live mode, sets `broker.active` to a live broker by default, or adds a
  reachable live order path without explicit opt-in.
- Orders must be idempotent (unique client order id); retries query order status first.
- Scheduled jobs must be idempotent per (job, trading_date) and respect the single-leader advisory lock.

## Secrets and security
- No secrets in code, `config/config.yaml`, tests, fixtures, logs, audit payloads or docs. Secrets
  come from `.env`/env only; `.env` must never be committed.
- New secret-bearing fields should be covered by redaction (`backend/app/core/redaction.py`,
  `logging.secret_patterns` in config).
- Mutating endpoints need owner auth (`require_owner` in `backend/app/api/http.py`); read endpoints
  need `require_user`.
- CSV export: watch for formula injection from provider-supplied text (cells starting with = + - @).

## Tests and quality
- New or changed domain logic needs tests, ideally written first, using worked examples from the spec.
  Metric changes should keep the golden fixtures and `backend/tests/unit/etf/test_accuracy.py`
  (SC-002) passing.
- Bug fixes should include a regression test.
- Unit tests run with `STORAGE=memory`; Postgres tests are opt-in via `RUN_DB_TESTS=1`.
- `ruff check app tests` (line length 120) must pass. mypy is not enforced yet; don't block on it.
- Commit subjects should be conventional commits (`feat:`, `fix:`, `docs:`, ...).

## Ignore
- `.cursor/skills/`, `.agents/skills/`, `.specify/` templates and scripts, `skills-lock.json`,
  and `memgraph-platform/` (agent tooling, not product code).
- Style-only nits already covered by ruff.
- Unrelated pre-existing issues outside the PR diff; mention them at most once in the summary.
