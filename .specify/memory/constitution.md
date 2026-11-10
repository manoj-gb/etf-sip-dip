# INSIDER ETF Platform Constitution

## Core Principles

### I. Paper First, Live by Explicit Opt-In
Every order path defaults to `PaperBroker`. Live execution requires: the live-enable checklist fully green (static IP registered, N paper days within tolerance, kill switch tested), a typed confirmation in Settings, and an audit event. Live can be disabled instantly by the kill switch.

### II. Everything Is Auditable and Replayable
Every decision, order, fill, charge, model prediction and configuration change is written to the append-only `audit_events` table and structured JSON logs. Each daily decision stores a snapshot of its inputs and the config version used, so any day can be replayed to the identical outcome. Audit rows are never updated or deleted.

### III. Everything Is Configurable (No Magic Numbers)
All times, thresholds, weights, limits, provider choices and modes live in typed, validated configuration (defaults -> `config/config.yaml` -> `.env` for secrets -> database overrides). Config changes are versioned, diff-previewed, reversible, and applied without restart. A literal that a user might reasonably want to change MUST NOT appear in code.

### IV. Test-First for Domain Logic (NON-NEGOTIABLE)
Domain logic (carry/dip rules, allocation, cost model, ledger, lots, metrics, risk engine) is written test-first with worked examples from the spec as test cases. Domain code has no dependency on brokers, databases, or HTTP.

### V. No Look-Ahead, Baselines First
Features and labels use only information available at decision time. Every model is evaluated by walk-forward and live outcome labelling, and MUST beat a baseline (always-buy, rule-only dip) over a configurable period before it may influence trades. New models start in shadow mode.

### VI. Cost-Aware
Every simulated or real trade carries itemised charges (brokerage, STT, stamp duty, exchange, SEBI, GST, DP). Backtests use the exact cost schedule of the selected broker. Performance claims are net of costs.

### VII. Ports and Adapters, Simplicity
Brokers, market data, and ML models sit behind ports (`BrokerPort`, `MarketDataPort`, `ModelPort`). Modular monolith; no new service, store or abstraction without a written justification (YAGNI).

### VIII. Fail Safe and Resilient
Every external call has a timeout, bounded retries with backoff, rate limiting and a circuit breaker with a defined fallback. Orders are idempotent (unique client order id) so a retry can never buy twice. When data is stale or a breaker is open the system skips and alerts; it never guesses. Exactly one worker may execute scheduled jobs. See ADR-006.

## Additional Constraints
- Stack: Python 3.12, FastAPI, SQLAlchemy 2 async, Alembic, PostgreSQL; React 18, Vite, TypeScript, Tailwind.
- Money is `Decimal`/integer paise, never float. All timestamps stored UTC, displayed and scheduled in `Asia/Kolkata`.
- Secrets only in `.env`/secret store; never in config files, logs, or audit payloads.
- Strategy Lab (intraday/options, pledge) is gated behind a holdings threshold and the validation gate in spec 008.

## Development Workflow
- Spec-kit flow per feature: specify -> clarify -> plan -> checklist -> tasks -> analyze -> implement, with review gates after spec and plan.
- Plans must pass the Constitution Check before research and after design.
- Pull requests verify compliance; deviations are recorded in the plan's Complexity Tracking.
- Git: branch per spec, protected `main`, PR with green CI, conventional commits, semver tags. Agent behaviour rules live in `AGENTS.md`.

## Governance
This constitution supersedes other practices. Amendments require a written rationale, version bump, and update of dependent templates/specs.

**Version**: 1.1.1 | **Ratified**: 2026-11-10 | **Last Amended**: 2026-11-10 (settings live in one config/config.yaml)
