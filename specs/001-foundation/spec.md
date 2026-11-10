# Feature Specification: Foundation (config, audit, scheduler, ports, calendar)

**Feature Branch**: `001-foundation` | **Created**: 2026-11-10 | **Status**: Draft

**Input**: Shared platform base: layered configuration, append-only audit, scheduler, market calendar, broker/data/notifier ports with Paper adapter, auth.

## User Scenarios & Testing

### User Story 1 - Change any setting safely (P1)
Investor edits timings and rules in Settings, previews the diff, saves; it takes effect without restart and can be rolled back.
**Why**: Constitution III; every other feature depends on it.
**Independent Test**: Change `schedule.decision_window_start`; the next scheduler reload registers the new time; rollback restores the old one.
**Acceptance**:
1. **Given** valid change, **When** saved, **Then** a new `config_versions` row and an audit event exist and the worker uses it for the next job.
2. **Given** `decision_window_start` later than `order_cutoff`, **When** saved, **Then** save is rejected with a field-level error and nothing changes.
3. **Given** version 7 active, **When** rolled back to 5, **Then** version 8 is created equal to 5.

### User Story 2 - Trace everything that happened (P1)
Any event (config change, job run, order) appears in an audit log queryable by date, type, entity, correlation id.
**Independent Test**: Run a fake job; query returns its events in order; UPDATE/DELETE on audit rows fails.
**Acceptance**: 1. **Given** a job run, **Then** start/end/failure events with config_version exist. 2. **Given** an attempt to modify an audit row, **Then** the database rejects it.

### User Story 3 - Scheduled jobs driven by config and the NSE calendar (P1)
Jobs run only on trading days at configured times, idempotently.
**Acceptance**: 1. **Given** a holiday, **Then** market jobs do not run and a "skipped: holiday" event is logged. 2. **Given** the worker restarts mid-window, **Then** a job already completed for that trading date is not run again. 3. **Given** a missed window, **Then** behavior follows config (`skip` or `run_late_until`).

### User Story 4 - Swap broker/data providers by configuration (P2)
**Independent Test**: With `broker.active=paper`, a placed order fills in simulation; switching to a stub provider changes nothing else.
**Acceptance**: 1. **Given** provider list [A,B] and A fails, **Then** B is used and the failover is logged. 2. **Given** all fail or quote older than `require_fresh_quote_sec`, **Then** data port raises `NoFreshQuote` (never guesses).

### User Story 5 - Protected access and kill switch (P2)
Single-user login; kill switch blocks all order placement immediately; live mode requires checklist plus typed confirmation.

### Edge Cases
- Clock skew or DST: not applicable (IST) but all storage in UTC.
- Config edited while a job runs: job keeps its captured version.
- Secrets appear in a payload: redaction removes configured secret patterns before audit write.
- Database unavailable at job time: job fails loudly, notification sent, no partial orders.

## Requirements

- **FR-001**: Resolve config via defaults, YAML, env (secrets), DB overrides; expose typed accessors per group (see `docs/architecture/config-reference.md`).
- **FR-002**: Validate config cross-field rules before save; reject atomically.
- **FR-003**: Version every save; support diff, history, rollback, YAML import/export (secrets excluded).
- **FR-004**: Append-only `audit_events`; DB-enforced immutability.
- **FR-005**: Structured JSON logging with correlation ids; secret redaction.
- **FR-006**: Scheduler reads schedule config, re-registers on change, supports cron-like and HH:MM triggers, idempotent per (job, trading_date).
- **FR-007**: Trading calendar from NSE holidays plus overrides and special sessions; `is_trading_day`, `next_trading_day`, `trading_days_in_month`.
- **FR-008**: Ports: `BrokerPort`, `MarketDataPort`, `NotifierPort`, `ClockPort`, `ModelPort` (interface only here); `PaperBroker` and `FakeMarketData` adapters.
- **FR-009**: Provider fallback chain with logged failover.
- **FR-010**: Single-user authentication; session/API key.
- **FR-011**: Kill switch and mode (paper/live) enforced inside `BrokerPort` wrapper, not only in UI.
- **FR-012**: Health endpoint and job-status API (last run, next run, result).
- **FR-013**: Notifications via Telegram/email for configured events.
- **FR-014**: Resilience toolkit per ADR-006: timeouts, bounded retries with backoff and jitter (safe calls only), outbound token-bucket rate limiter per provider, circuit breaker per provider with persisted state, all driven by `resilience.*` and `ratelimit.*` config.
- **FR-015**: Idempotent order placement: unique client order id per (decision, ETF, attempt); retry queries order status first.
- **FR-016**: Single-leader job execution via DB advisory lock so a second worker cannot run jobs.
- **FR-017**: Auth hardening: Argon2id, secure session cookies, idle/absolute timeouts, login rate limit and lockout, optional TOTP, optional read-only viewer role.
- **FR-018**: In-process TTL caches (config, calendar, metric registry) with `cache.*` TTLs; no caching of decision-time quotes beyond freshness limit.
- **FR-019**: Inbound rate limiting for login and mutating endpoints.
- **FR-020**: Readiness and liveness endpoints; graceful shutdown that never leaves an unrecorded half-placed order batch.

### Key Entities
Config version, Audit event, Job run, Trading calendar day, Provider status, Broker cost schedule.

## Success Criteria
- **SC-001**: A schedule change takes effect within 60 seconds with no restart.
- **SC-002**: 100% of config changes, job runs and orders have audit events.
- **SC-003**: Replaying a day's decision from its snapshot reproduces the stored result (0 mismatches in tests).
- **SC-004**: Paper-only deployment starts from `docker compose up` in under 5 minutes on a fresh machine.

## Assumptions
- Single user; no multi-tenant concerns.
- NSE holiday source reachable, with file fallback.
- Live broker adapters are specified but only Paper is required for acceptance of this feature; Dhan adapter contract defined here, implemented with spec 003/live round.
