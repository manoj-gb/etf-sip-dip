# INSIDER

India-focused ETF SIP platform: screener, dip-aware daily SIP, audited paper ledger, ML model lab, and backtests. Live trading and Strategy Lab are later phases.

## Status

Foundation (`specs/001-foundation`) is **done**: config, audit, scheduler, paper broker, resilience, and alerts. The React UI Design System & App Shell (`specs/006-ui-design-system`) foundation lives in `frontend/app/` (served at `/app/`), alongside the legacy vanilla-JS pages in `frontend/src/` during the strangler migration. Page implementations follow each feature's spec (`002`–`005`).

## Stack (planned)

- Backend: Python 3.12, FastAPI, PostgreSQL, worker (APScheduler)
- Frontend: React, Vite, TypeScript, Tailwind
- Default execution: paper trading; live via broker API later (Dhan preferred)

## Docs

| Path | Purpose |
|---|---|
| [AGENTS.md](AGENTS.md) | Rules for AI coding agents |
| [.specify/memory/constitution.md](.specify/memory/constitution.md) | Project principles |
| [docs/getting-started.md](docs/getting-started.md) | How to start the API, open Swagger, and run tests |
| [docs/current-costs.md](docs/current-costs.md) | What the running foundation costs today (no future items) |
| [docs/architecture/](docs/architecture/) | Overview, ADRs, config reference |
| [specs/](specs/) | Feature specs (001–009) |

## Feature map

1. `001-foundation` — config, audit, scheduler, ports, resilience
2. `002-etf-universe-screener` — ETF screener
3. `003-sip-dip-engine-paper-ledger` — dip SIP + ledger
4. `004-ml-model-lab` — models and metrics
5. `005-backtest-projection` — backtests and projections
6. `006-ui-design-system` — UI design
7. `007` / `008` — pledge + Strategy Lab (spec only for now)
8. `009-platform-ops` — CI/CD, backups, alerts

## Local tooling (not product)

- `memgraph-platform/` — Memgraph for agent context
- `.cursor/skills/` — Cursor agent skills
- `.specify/` — Spec Kit templates and scripts

## Next step

Next feature: `specs/002-etf-universe-screener`. Run the API via [docs/getting-started.md](docs/getting-started.md).
