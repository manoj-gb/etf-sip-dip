# ADR-004: Append-only audit and deterministic replay

Status: Accepted

## Decision
- `audit_events(id, ts_utc, actor, event_type, entity_type, entity_id, correlation_id, config_version, payload_json)` is append-only (DB triggers reject UPDATE/DELETE).
- Every `daily_decision` stores `inputs_snapshot` (quotes, reference prices, iNAV, carry, model outputs, calendar facts) and `config_version`.
- `ReplayService.replay(decision_id)` re-runs the pure domain evaluation from the snapshot and must reproduce the stored outcome; a mismatch raises an audit alert.
- Broker raw requests/responses (secrets redacted) are stored with orders.

## Consequences
- Storage grows (small: ~3 ETFs x trading days). Retention is configurable but defaults to forever.
- Domain evaluation must be pure and deterministic (no clock/network inside).
