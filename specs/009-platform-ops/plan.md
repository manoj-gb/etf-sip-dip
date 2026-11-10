# Implementation Plan: Platform Operations

**Branch**: `009-platform-ops` | **Spec**: [spec.md](spec.md)

## Summary
CI/CD on GitHub Actions, Docker/compose profiles, verified backups, metrics and alerting, Caddy edge, runbooks.

## Technical Context
**Tooling**: GitHub Actions, Docker, docker compose, Caddy, pg_dump/pg_basebackup, prometheus-client (metrics endpoint) with optional Prometheus/Grafana later, gitleaks/trufflehog, pip-audit/npm audit, Renovate | **Testing**: workflow tests on a sample PR, restore drill script | **Target**: Linux VPS or Windows home server via Docker | **Scale**: single instance

## Constitution Check
VIII fail safe: alerts and deploy guard. II audit: deploy and restore events recorded. VII simplicity: no Kubernetes/LB/Redis. PASS.

## Project Structure
```text
.github/workflows/ ci.yml, release.yml, nightly.yml
deploy/ docker-compose.yml, compose.paper.yml, compose.live.yml, Caddyfile
deploy/backup/ backup.sh, restore.sh, verify.sh
docs/runbooks/
backend/app/api/routers/metrics.py (Prometheus text format), health.py
```

## Key Decisions
- Metrics exposed in Prometheus format from the API; start with an in-app status page and alert rules evaluated by a worker job; add Prometheus/Grafana only if needed.
- Alerts reuse `NotifierPort` from 001.
- Deploy guard reads `schedule.*` windows to block deploys near the decision window.
- Backups: pg_dump nightly; verify script restores into a temp database and runs the ledger invariant query.

## Complexity Tracking
None.
