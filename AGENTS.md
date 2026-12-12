# AGENTS.md - Instructions for AI coding agents (Cursor, Claude, others)

Single source of truth for how agents work in this repo. `CLAUDE.md` only points here. Behavioural principles adapted from [andrej-karpathy-skills](https://github.com/multica-ai/andrej-karpathy-skills), merged with this project's rules.

**Tradeoff:** these rules favour caution over speed. For trivial edits, use judgement.

## 0. Project in one paragraph
India-focused ETF SIP platform: Tickertape-style ETF screener, a daily dip-aware SIP engine (carry-forward, buy near close on down days, split across ETFs), a fully audited paper ledger (live later via Dhan), an ML lab comparing models (incl. Jev) with live metrics, and backtests. Strategy Lab (intraday/options) and pledge/margin are designed but NOT to be built yet. Modular monolith: FastAPI + PostgreSQL + worker + React.

## 1. Read before you act
Always load, in this order, what applies to the task:
1. `.specify/memory/constitution.md` (non-negotiable principles)
2. `docs/architecture/overview.md`, relevant `docs/architecture/adr/*` (ADR-007 before touching any table), `docs/architecture/config-reference.md`
3. The feature folder `specs/NNN-name/` (`spec.md`, `plan.md`, `data-model.md`, `contracts/openapi.yaml`, `tasks.md`)
If code and spec disagree, stop and ask; do not silently pick one. Update the spec in the same change when a decision changes.

## 2. Think before coding
- State assumptions explicitly. If uncertain, ask.
- If several interpretations exist, present them; do not pick silently.
- If a simpler approach exists, say so and push back.
- If something is unclear, stop, name what is confusing, ask.

## 3. Simplicity first
- Minimum code that solves the request. No speculative features or single-use abstractions.
- Exception, by constitution: anything a user may want to tune (times, thresholds, weights, limits, providers) MUST be config, never a literal. Configurability here is required, not speculative.
- No error handling for impossible cases; but external I/O (brokers, data, Jev) always has timeout, retry policy and failure behaviour (see section 6).
- If 200 lines could be 50, rewrite.

## 4. Surgical changes
- Touch only what the task requires; match existing style.
- Do not refactor or "improve" unrelated code; mention unrelated issues instead.
- Remove only the imports/variables your change orphaned.
- Every changed line must trace to the request.

## 5. Goal-driven execution
Turn tasks into verifiable goals and loop until verified:
- New logic -> failing test first, then pass. Bug -> reproducing test first. Refactor -> tests green before and after.
- For multi-step work state a plan: `1. step -> verify: check`.
- Work one `tasks.md` phase at a time. After each phase run the tests, report results, then wait for "continue".
- One feature per chat/session. Never start a later spec (especially 007/008) unless asked.

## 6. Project rules (from the constitution and ADRs)
- **Paper first.** Default broker is `PaperBroker`. Never enable live trading or call a live order API without explicit user instruction.
- **Domain purity.** `domain/` has no network, DB, clock or randomness; use injected ports (`BrokerPort`, `MarketDataPort`, `ModelPort`, `ClockPort`).
- **Audit everything.** Decisions, orders, fills, config changes write `audit_events`. Never update/delete audit rows. Store inputs snapshot + config version on every decision.
- **Config, not constants.** Typed config groups per `config-reference.md`. Secrets only via env, never in code, logs, config files or audit payloads.
- **Money** is integer paise or `Decimal`, never float. Timestamps UTC in storage, IST in UI/schedules.
- **Idempotency.** One decision per (plan, trading_date). Orders carry a unique client order id so a retry can never buy twice.
- **Resilience.** Every external call: timeout, bounded retries with backoff+jitter (safe calls only), rate limiter, circuit breaker, defined fallback. On stale data or open breaker: skip and log, never guess (ADR-006).
- **No look-ahead** in ML features/labels. Models start in shadow mode and must beat baselines before gating.
- **Costs** (brokerage, STT, stamp, exchange, SEBI, GST, DP) apply to every simulated and real trade.
- **Schema per feature** (ADR-007). Tables live in `app` (001, 009), `etf` (002), `sip` (003), `ml` (004), `backtest` (005), `margin` (007), `strategy` (008); `public` only has `alembic_version`. New migrations write the schema in every statement, FKs point `sip -> etf -> app` only, table names stay unique across schemas, app SQL uses bare names via the database `search_path`. State the schema in each `data-model.md`. Guard test: `backend/tests/unit/test_schema_layout.py`.
- **No new service/datastore** without a written justification in the plan's Complexity Tracking.

## 7. Workflow (spec-kit, `.specify/`)
`specify -> clarify -> plan -> checklist -> tasks -> analyze -> implement`, with review gates after spec and plan. Skills live in `.cursor/skills/` (`speckit-*`). Features are numbered in `specs/`; build order: 001, 006 (parallel), 002, 003, 004, 005, 009; 007 and 008 are spec-only.

## 8. Skills: which to use when (all in `.cursor/skills/`)
| Situation | Skill |
|---|---|
| Starting/understanding a feature | `spec-driven-development`, `planning-and-task-breakdown` |
| Implementing a task | `incremental-implementation`, `test-driven-development` |
| Designing endpoints/modules | `api-and-interface-design` |
| Auth, input, secrets, brokers | `security-and-hardening` |
| Logging, metrics, alerts | `observability-and-instrumentation` |
| Pipelines, quality gates | `ci-cd-and-automation` |
| Commits, branches, PRs | `git-workflow-and-versioning` |
| Failing test/bug | `debugging-and-error-recovery` |
| Before merging | `code-review-and-quality` |
| UI work | `frontend-ui-engineering` |
| Decisions and docs | `documentation-and-adrs` |
| Releasing | `shipping-and-launch` |
| Speed/slow queries | `performance-optimization` |
| Using library/broker docs | `source-driven-development` |
| Quality bar / stress-test a plan | `constraint-driven-development`, `doubt-driven-development` |
| Long sessions | `context-engineering` |
| Spec-kit steps | `speckit-*` |
Do not add duplicate skill folders elsewhere (`.agents/`, `.claude/`); `.cursor/skills/` is the single set.

## 9. Git conventions
- Work only on a branch. Before any file change, commit, or push, check the current branch. If it is `main`, create and switch to a new branch from `main` first.
- Name the branch for the change: `feat/<short-name>`, `fix/<short-name>`, `docs/<short-name>`, `test/<short-name>`, `chore/<short-name>`, `refactor/<short-name>`, `ci/<short-name>`, `perf/<short-name>`, or `build/<short-name>`. Spec feature work may also use `NNN-short-name`.
- `main` is protected. Changes reach `main` only through a pull request with CI green. Do not push `main`.
- Conventional commits (`feat:`, `fix:`, `docs:`, `test:`, `chore:`); small, reviewable commits; never commit `.env` or secrets.
- Tag releases `vMAJOR.MINOR.PATCH`; deploy by tag, roll back by redeploying the previous tag.

## 10. Do not
- Edit `.specify/` templates or scripts unless asked.
- Touch `memgraph-platform/` (tooling for agent context, not part of the product).
- Weaken a safeguard (kill switch, live checklist, risk limits, audit immutability) to make a test pass.

## These rules are working if
Diffs are small and traceable, tests come before logic, questions come before mistakes, and no live-trading path is ever reachable by accident.
