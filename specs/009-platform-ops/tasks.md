# Tasks: Platform Operations

Depends on 001. Start CI early (right after 001 Phase 1); the rest before live mode.

## Phase 1: CI (P1)
- [x] T001 `.github/workflows/ci.yml`: ruff, pytest, migration up/down, frontend `node --check`, Docker build. mypy is deferred until `mypy app` is clean. Frontend build and a11y wait until the React app in 006 exists.
- [x] T002 [P] gitleaks and pip-audit; conventional-commit lint on pull request commits; branch protection steps in `docs/ci.md`. Enabling the rule is a GitHub setting, not a repo file.
- [ ] T003 `release.yml`: on tag, build and publish images

## Phase 2: Containers and environments (P1/P2)
- [ ] T004 Dockerfiles (non-root, health checks) for api, worker, web
- [ ] T005 compose profiles for local, paper, live; per-environment config and secrets layout
- [ ] T006 Deploy guard using schedule windows; rollback procedure

## Phase 3: Backups (P1)
- [ ] T007 `backup.sh`, `restore.sh`, `verify.sh` (ledger invariant check); retention; backup age alert
- [ ] T008 Monthly restore drill runbook and record in `backup_records`

## Phase 4: Observability and alerts (P1)
- [ ] T009 `/metrics`, `/health/live`, `/health/ready`
- [ ] T010 Alert rules and delivery via `NotifierPort`; status page endpoint and UI card

## Phase 5: Edge and runbooks (P2/P3)
- [ ] T011 Caddyfile: TLS, rate limits, headers, restrict `/metrics`
- [ ] T012 Runbooks in `docs/runbooks/` (token failure, provider outage, double-order suspicion, restore, secret rotation, emergency stop)
