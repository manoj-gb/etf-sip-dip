# Tasks: Foundation

**Input**: `specs/001-foundation/` | Tests included (constitution IV). Format: `[ID] [P?] [Story] description`.

## Phase 1: Setup
- [ ] T001 Create `backend/`, `frontend/`, `config/`, `docker-compose.yml` per plan
- [ ] T002 [P] Backend project (pyproject, ruff, mypy, pytest) in `backend/pyproject.toml`
- [ ] T003 [P] Postgres service + Alembic init in `backend/app/adapters/db/`

## Phase 2: Foundational
- [ ] T004 Domain `money.py` (paise helpers) and `calendar.py` with tests in `backend/tests/unit/`
- [ ] T005 Logging with correlation id + redaction in `backend/app/core/logging.py`
- [ ] T006 `ClockPort` + system/fake clock in `backend/app/core/clock.py`
- [ ] T007 Migration: all tables from data-model.md incl. audit immutability trigger

## Phase 3: US1 Config (P1)
- [ ] T008 [P] [US1] Failing tests: layering, cross-field validation, rollback in `tests/unit/config/`
- [ ] T009 [P] [US1] Pydantic models per group in `backend/app/config/models/`
- [ ] T010 [US1] `ConfigService` (layers, versions, diff, export/import) in `backend/app/config/service.py`
- [ ] T011 [US1] Config API router per `contracts/openapi.yaml`

## Phase 4: US2 Audit (P1)
- [ ] T012 [P] [US2] Tests: append, query filters, immutability (integration)
- [ ] T013 [US2] Audit writer + repo + `/audit` router

## Phase 5: US3 Scheduler (P1)
- [ ] T014 [P] [US3] Tests: holiday skip, idempotency, restart, missed window
- [ ] T015 [US3] Calendar adapter (NSE holidays + overrides) and `/calendar`
- [ ] T016 [US3] `run_job` wrapper (job_runs, audit, config_version capture)
- [ ] T017 [US3] APScheduler registration + config watcher; `/jobs`

## Phase 6: US4 Ports (P2)
- [ ] T018 [P] [US4] Contract tests for BrokerPort/MarketDataPort (shared suite)
- [ ] T019 [US4] `PaperBroker`, `FakeMarketData`, `ChainedMarketData` with freshness
- [ ] T020 [US4] Stubs/contracts for Dhan, Kite, Groww adapters (interfaces only, marked NotImplemented)

## Phase 7: US5 Access and risk (P2)
- [ ] T021 [P] [US5] Tests: guarded broker blocks on kill switch/mode/caps
- [ ] T022 [US5] Auth, `GuardedBroker`, kill switch, live checklist, mode endpoints
- [ ] T023 Notifier port + Telegram/email adapters

## Phase 7b: Resilience and security hardening (ADR-006)
- [ ] T026 [P] Tests first: retry/backoff (jitter bounds), token bucket, circuit breaker state machine, idempotent client order id
- [ ] T027 `core/resilience/` (timeout wrapper, retry, rate limiter, breaker) wired into `ChainedMarketData` and broker adapters; persist state in `provider_status`
- [ ] T028 Advisory-lock single-leader worker; test that a second worker runs no jobs
- [ ] T029 Auth hardening (Argon2id, cookies, timeouts, lockout, optional TOTP, viewer role) with tests
- [ ] T030 In-process TTL caches and inbound rate limits (`cache.*`, `ratelimit.*`)
- [ ] T031 Readiness/liveness endpoints and graceful shutdown test (no unrecorded half-placed batch)

## Phase 8: Polish
- [ ] T024 `/health`, job status page data, quickstart verification
- [ ] T025 Replay harness skeleton (pure evaluation hook) for spec 003

## Dependencies
T001-T007 block everything. US1-US3 after Phase 2; US4 needs US1; US5 needs US1+US4.
