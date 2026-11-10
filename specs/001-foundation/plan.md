# Implementation Plan: Foundation

**Branch**: `001-foundation` | **Date**: 2026-11-10 | **Spec**: [spec.md](spec.md)

## Summary
Typed layered config with versioning, immutable audit, calendar-aware idempotent scheduler, and port definitions with Paper/Fake adapters. Basis for all other features.

## Technical Context
**Language/Version**: Python 3.12 | **Primary Dependencies**: FastAPI, SQLAlchemy 2 (async), Alembic, Pydantic v2, pydantic-settings, APScheduler 3, structlog, httpx, tenacity | **Storage**: PostgreSQL 16 | **Testing**: pytest, pytest-asyncio, testcontainers/ docker postgres, hypothesis for config validation | **Target Platform**: Docker (Linux) | **Project Type**: web-service + worker | **Performance Goals**: config reload < 1s; scheduler drift < 2s | **Constraints**: no secrets in DB/logs; UTC storage | **Scale/Scope**: single user, < 10k audit rows/month

## Constitution Check
- I Paper first: PaperBroker default; mode enforced in port wrapper. PASS
- II Audit/replay: audit table + immutability triggers. PASS
- III Configurable: central ConfigService. PASS
- IV Test-first: config validation, calendar, idempotency tested before code. PASS
- V/VI: n/a here (ports only). VII: modular monolith. PASS

## Project Structure
```text
specs/001-foundation/ (spec, plan, research, data-model, quickstart, contracts/, checklists/, tasks)
backend/
  app/
    core/        # logging, clock, ids, audit writer, redaction
    config/      # models/*.py (per group), service.py, layers.py, validators.py
    domain/      # calendar.py, money.py
    application/ # run_job.py, config_use_cases.py
    adapters/
      db/        # models.py, repos.py, migrations (alembic/)
      broker/    # paper.py, (dhan.py, kite.py, groww.py stubs)
      data/      # fake.py, chain.py
      notify/    # telegram.py, email.py
    api/         # routers: config, audit, jobs, health, auth
    worker/      # scheduler.py, jobs registry
  tests/{unit,integration,contract}
config/config.yaml
docker-compose.yml
```
**Structure Decision**: web application layout per constitution; api and worker share `app/`.

## Key Design Decisions
- Config layering and versioning: ADR-003. Audit/replay: ADR-004.
- Job idempotency: unique `(job_name, trading_date)` in `job_runs` with status; "run" acquires via insert-or-skip.
- Scheduler: APScheduler `AsyncIOScheduler` with DB-backed config; a watcher polls `config_versions.max(id)` every 10s and re-registers triggers.
- Port wrapper `GuardedBroker` checks kill switch, mode, daily caps before delegating.
- Provider chain: `ChainedMarketData(providers, freshness)`.

## Production readiness (ADR-006)
- `backend/app/core/resilience/`: `timeouts.py`, `retry.py` (tenacity, jitter), `ratelimit.py` (token bucket), `breaker.py` (closed/open/half-open, persisted), composed as a decorator stack on adapters: rate limit -> breaker -> retry -> timeout.
- Single-leader worker via `pg_try_advisory_lock`; idempotent client order ids; auth hardening and optional TOTP; TTL caches; readiness endpoint reports DB, scheduler, provider breaker states.
- Constitution Check addition: VIII Fail safe and resilient -> PASS.

## Complexity Tracking
None.
