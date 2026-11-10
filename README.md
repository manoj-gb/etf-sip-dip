# INSIDER

India-focused ETF SIP platform: screener, dip-aware daily SIP, audited paper ledger, ML model lab, and backtests. Live trading and Strategy Lab are later phases.

## Status

Design and architecture only. Specs live under `specs/`. Application code (`backend/`, `frontend/`) is not built yet.

## Stack (planned)

- Backend: Python 3.12, FastAPI, PostgreSQL, worker (APScheduler)
- Frontend: React, Vite, TypeScript, Tailwind
- Default execution: paper trading; live via broker API later (Dhan preferred)

## Docs

| Path | Purpose |
|---|---|
| [AGENTS.md](AGENTS.md) | Rules for AI coding agents |
| [.specify/memory/constitution.md](.specify/memory/constitution.md) | Project principles |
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

Implement `specs/001-foundation` on branch `001-foundation`, following Spec Kit and `AGENTS.md`.
