# ADR-007: One Postgres schema per feature area

Status: Accepted

## Context
Everything lived in `public`. The finished product will have about 65 tables (001: 8, 002: 10, 003: 12, 004: 8, 005: 7, 007: 4, 008: 12, 009: 4). One flat namespace makes it hard to see which table belongs to which feature, and hides dependencies between them. Still a modular monolith with one database (ADR-001); this only adds namespaces.

## Decision

### Schemas
| Schema | Owns | Spec |
|---|---|---|
| `app` | platform: config_versions, audit_events, job_runs, trading_calendar, provider_status, login_attempts, encrypted_secrets, later releases, backup_records, alert_rules, alert_events | 001, 009 |
| `etf` | ETF universe and screener data | 002 |
| `sip` | SIP plans, decisions, orders, fills, lots, cash ledger, holdings view, `broker_cost_schedules` | 003 |
| `ml` | model registry, runs, predictions, metrics | 004 |
| `backtest` | backtest runs, results, sweeps, projections | 005 |
| `margin` | haircuts, pledge requests, margin snapshots | 007 |
| `strategy` | strategies, deployments, instrument master | 008 |

`public` holds only `alembic_version`. Nothing else may be created there.

### Rules
1. **Owner schema.** A table, enum type, function, view or materialized view lives in the schema of the feature that owns it. Each spec's `data-model.md` states the schema.
2. **Dependency direction.** Foreign keys may point `sip -> etf -> app`, and `ml`, `backtest`, `margin`, `strategy` may point at `sip`, `etf`, `app`. Never the other way (`etf` must not reference `sip`). If you need to, stop and write a new ADR.
3. **Unique names.** Table names are unique across all schemas, because the app uses bare names through `search_path`.
4. **Migrations.** One migration per spec. Write the schema out in every statement (`CREATE TABLE ml.model_registry`, `REFERENCES etf.etfs (id)`, `CREATE TYPE ml.model_mode`). Start with `CREATE SCHEMA IF NOT EXISTS <name>`. If the schema is new, also append it to the database `search_path` (see below). Migrations `0001` to `0003` were written before this rule and stay as they are; `0004_schemas` moved their objects.
5. **Runtime.** Application SQL uses bare table names. `search_path` is a database default set by migration (`ALTER DATABASE ... SET search_path = app, etf, sip, public`), not a connection option, because the Neon pooler ignores startup parameters. Each migration that adds a schema updates that setting with the full list.
6. **Version table.** `alembic_version` stays in `public` (`version_table_schema` in `env.py`).
7. **Moves and renames.** Never move a table between schemas or rename a schema without a new migration and a new ADR. Audit rows and ledger rows are never rewritten by a move.
8. **Guard test.** `backend/tests/unit/test_schema_layout.py` fails if an object made before `0004` has no schema, if two schemas share a table name, or if a later migration creates an object without a schema.

## Consequences
- A person or agent reading `etf.` or `sip.` knows the feature at once; per-schema grants and backups become possible later.
- Slightly more verbose migrations; bare names in application code are unchanged.
- Cross-schema joins are normal and allowed in the direction of rule 2.
