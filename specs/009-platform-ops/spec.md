# Feature Specification: Platform Operations (CI/CD, backups, observability, deployment)

**Feature Branch**: `009-platform-ops` | **Created**: 2026-11-10 | **Status**: Draft

**Input**: Production-grade delivery and operations for a single-owner system that will eventually place real orders: git workflow, CI/CD, environments, backups, monitoring and alerting, reverse proxy, runbooks. Resilience and auth live in 001 (ADR-006).

## User Scenarios & Testing

### User Story 1 - Safe change pipeline (P1)
Every change goes through PR + CI; only green builds can merge or deploy.
**Independent Test**: Open a PR that breaks a unit test; merge is blocked. Open one that passes; merge allowed.
**Acceptance**: 1. **Given** a PR, **Then** CI runs lint, unit tests, migration up/down, frontend syntax check, Docker build, dependency and secret scan, and conventional-commit lint. Type-check (mypy) becomes required after the current mypy errors are fixed. Frontend build and a11y apply once the React app exists. 2. **Given** a failure in any step, **Then** merge is blocked. 3. **Given** a version tag, **Then** images are built and published for deploy.

### User Story 2 - Reproducible deploy and rollback (P1)
**Acceptance**: 1. **Given** tag vX, **When** deployed, **Then** migrations run, health/readiness pass before traffic. 2. **Given** a bad release, **When** redeploying the previous tag, **Then** service recovers without data loss (migrations backward-compatible for one release).

### User Story 3 - Backups that restore (P1)
**Acceptance**: 1. Daily dump (and WAL/PITR if available) stored off-host with retention 30 daily / 12 monthly. 2. A scripted restore into a scratch DB verifies row counts and the ledger invariant. 3. Monthly restore drill recorded.

### User Story 4 - Know when something is wrong (P1)
**Acceptance**: 1. **Given** a missed decision window, open circuit breaker, token refresh failure, replay mismatch or ledger invariant failure, **Then** an alert is sent within 1 minute. 2. **Given** the metrics endpoint, **Then** job outcomes, decision latency, provider errors and breaker states are visible on a status page.

### User Story 5 - Environments (P2)
local (fake adapters) -> paper server -> live. Config and secrets are separate per environment; live requires the live checklist.

### User Story 6 - Secure edge (P2)
Reverse proxy terminates HTTPS, applies inbound rate limits, security headers, restricts admin paths.

### User Story 7 - Runbooks (P3)
Documented procedures: token refresh failed, provider outage, double-order suspicion, restore from backup, rotate secrets, emergency stop.

### Edge Cases
- Deploy during market hours: blocked by a deploy guard between pre-check and reconcile windows unless forced.
- Migration fails halfway: transaction/rollback; deploy aborts; previous version keeps serving.
- Backup job fails silently: alert on missing backup age > 26h.
- Clock drift on server: NTP check in readiness.
- Disk full: alert at 80%.

## Requirements
- **FR-001**: GitHub Actions workflows for CI, release, and nightly checks.
- **FR-002**: Branch protection and conventional-commit lint; semver tags.
- **FR-003**: Docker images per container (api, worker, web) with health checks and non-root users.
- **FR-004**: `docker-compose` profiles for local, paper, live.
- **FR-005**: Backup and verified-restore scripts; retention config.
- **FR-006**: Metrics + alert rules (see User Story 4) with Telegram/email delivery.
- **FR-007**: Reverse proxy config (Caddy) with TLS, rate limits, headers.
- **FR-008**: Deploy guard around market-critical windows (uses schedule config).
- **FR-009**: Dependency and secret scanning; renovation of dependencies.
- **FR-010**: Runbooks in `docs/runbooks/`.

### Key Entities
Release, Environment, Backup record, Alert rule, Runbook.

## Success Criteria
- **SC-001**: 100% of merged changes passed CI.
- **SC-002**: Rollback to previous tag completes in under 10 minutes.
- **SC-003**: Restore drill reproduces the ledger invariant with 0 mismatches.
- **SC-004**: Mean time to alert for the listed failure conditions under 1 minute.

## Assumptions
- Single server (VPS or home PC); no Kubernetes.
- GitHub as host; Telegram bot for alerts.
- Load balancer, Redis and message queue deliberately out of scope (ADR-006).
