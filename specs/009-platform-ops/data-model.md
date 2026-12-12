# Data Model: Platform Operations

Schema: `app` for every table below (ADR-007).

## releases
id; version; git_sha; deployed_at; environment enum(local, paper, live); deployed_by; status enum(deployed, rolled_back, failed); notes.

## backup_records
id; started_at; finished_at; kind enum(dump, wal); size_bytes; location; status; verified_at null; verify_result jsonb (row counts, ledger invariant).

## alert_rules
id; key; condition jsonb; severity; channels jsonb; enabled bool; cooldown_min.
## alert_events
id; ts; rule_key; severity; detail jsonb; delivered bool; acknowledged_at null.

## metrics (not stored; exposed live)
job_runs_total{job,status}, decision_latency_seconds, provider_errors_total{provider}, breaker_state{provider}, last_backup_age_seconds, ledger_invariant_ok.

Audit: releases, restores and alerts also write `audit_events` (spec 001).
