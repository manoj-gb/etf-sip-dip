# Architecture Overview

Status: Draft v1 (design only; no application code exists yet).

## 1. Goals
- Dip-aware monthly ETF SIP (India) with a fully audited paper ledger, later automatic live execution.
- Tickertape-style ETF screener.
- Multi-model ML lab with live accuracy tracking.
- Everything configurable; every decision replayable.
- Future: pledge ETFs for margin and run rule-based intraday/options strategies (Strategy Lab).

## 2. System context

```mermaid
flowchart LR
  User((Investor))
  subgraph platform [INSIDER Platform]
    Web[Web UI]
    Api[API]
    Worker[Worker]
    Db[(PostgreSQL)]
  end
  Dhan[Dhan broker API]
  FreeData[Angel/Fyers/Upstox quotes]
  Eod[NSE bhavcopy, AMFI, niftyindices]
  Jev[TypeSafe Jev API]
  Notify[Telegram / Email]
  User --> Web --> Api --> Db
  Worker --> Db
  Worker --> Dhan
  Worker --> FreeData
  Worker --> Eod
  Worker --> Jev
  Worker --> Notify
```

## 3. Containers

| Container | Tech | Responsibility |
|---|---|---|
| web | React, Vite, TS, Tailwind | All pages; reads/writes through API only |
| api | FastAPI | REST, config service, queries, user-triggered actions |
| worker | Python + APScheduler | Scheduled jobs (schedules read from config) |
| db | PostgreSQL (Neon) | System of record, audit log. One schema per feature area (ADR-007) |
| (optional) cache | none in v1 | Not needed; add only with justification |

API and worker share the same codebase (`backend/app`) and database; they never call each other over HTTP.

## 4. Layering (hexagonal)

```mermaid
flowchart TB
  api[api / worker entrypoints] --> application
  application --> domain
  application --> ports[ports: BrokerPort, MarketDataPort, ModelPort, ClockPort, NotifierPort, RepositoryPorts]
  adapters --> ports
  adapters -.implements.-> ports
```

- `domain`: pure Python (entities, value objects, rules, cost model, metrics). No I/O.
- `application`: use cases (EvaluateDay, PlaceOrders, ReconcileFills, TrainModel, RunBacktest).
- `adapters`: Postgres repos, Dhan/Kite/Groww/Paper brokers, data providers, Jev/sklearn models, notifiers.
- `config`: typed settings and layered resolution.
- `core`: logging, clock, ids, audit writer.

## 5. Modules

| Module | Spec | DB schema | Owns |
|---|---|---|---|
| foundation | 001 | `app` | config, audit, scheduler, ports, calendar |
| etf-universe | 002 | `etf` | instruments, metrics, screens |
| sip-engine | 003 | `sip` | plans, decisions, orders, fills, lots, ledger |
| ml-lab | 004 | `ml` | features, models, predictions, outcomes, metrics |
| backtest | 005 | `backtest` | simulations, projections |
| pledge-margin | 007 | `margin` | collateral tracking (future) |
| strategy-lab | 008 | `strategy` | strategies, risk engine (future) |
| platform-ops | 009 | `app` | releases, backups, alerts |
| ui | 006 | none | design system, pages |

Modules interact through application-layer interfaces and domain events recorded in audit, never through each other's tables directly (reads via query services).

Schema rules (ADR-007): foreign keys point `sip -> etf -> app` only; table names are unique across schemas; migrations write the schema out; the app uses bare names through the database `search_path`; `public` holds only `alembic_version`.

## 6. Daily flow (SIP)

```mermaid
sequenceDiagram
  participant S as Scheduler
  participant D as EvaluateDay
  participant M as MarketDataPort
  participant ML as ModelPort(s)
  participant B as BrokerPort
  participant DB as Postgres
  S->>D: at decision window start (config)
  D->>DB: load config version, plan, carry
  D->>M: quotes, previous close, iNAV
  D->>ML: predictions (shadow or gating)
  D->>D: dip rules + allocation + cost check
  D->>DB: save daily_decision (inputs snapshot)
  D->>B: place limit orders (if buy)
  B-->>D: order ids
  S->>D: reconcile at cutoff
  D->>DB: fills, charges, lots, cash_ledger, audit
```

## 7. Deployment

```mermaid
flowchart LR
  subgraph compose [docker-compose]
    web
    api
    worker
    pg[(postgres)]
  end
  vps[Static-IP VPS or home IP] --- compose
  compose --> Dhan2[Dhan]
```
Paper mode runs anywhere. Live mode requires the host's static IP registered with the broker.

## 8. Cross-cutting
- Time: `ClockPort` (injectable) so replays/backtests/tests control time. Calendar from NSE holidays plus config overrides.
- Resilience: jobs are idempotent via `(job, trading_date)` keys; a missed window is logged and, per config, skipped or carried.
- Observability: JSON logs with `correlation_id` = decision id; `/health`, `/metrics`-style job status page.
- Security: single-user auth (API key / password) in v1; secrets only via env; broker tokens encrypted at rest.

## 9. Related documents
- ADRs: `adr/ADR-001` to `ADR-007` (ADR-006: resilience, security, caching, delivery; ADR-007: schema per feature)
- `cost-comparison.md`, `config-reference.md`
- Feature specs: `specs/001`..`specs/009` (009: platform operations)
- Agent rules: `AGENTS.md` (single source; `CLAUDE.md` points to it)
