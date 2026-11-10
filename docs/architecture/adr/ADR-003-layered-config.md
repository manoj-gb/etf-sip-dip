# ADR-003: Layered, typed, versioned configuration

Status: Accepted

## Context
User requires every timing and rule to be changeable. Flat env vars were the trade agent's pain point.

## Decision
Resolution order (later wins): code defaults -> `config/config.yaml` (one file, groups as top-level keys) -> `.env` (secrets only) -> database overrides edited in the Settings UI.
- Pydantic model per group; invalid saves are rejected atomically.
- Each save creates a row in `config_versions` (full snapshot + diff) and an `audit_events` row.
- Worker reloads config between jobs; a running job uses the version captured at its start and records it.
- Rollback = create a new version copying an old one.
- Secrets are never stored in the DB or exported.

## Consequences
- Replays use the recorded config version.
- Schedules are config; changing them re-registers APScheduler triggers without restart.
- Slight complexity for the layer merge; mitigated by a single `ConfigService`.
