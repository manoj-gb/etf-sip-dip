# Quickstart: Platform Ops (target)

1. Push a branch; confirm CI runs all checks on the PR.
2. Tag `v0.1.0`; release workflow publishes images.
3. `docker compose -f deploy/docker-compose.yml -f deploy/compose.paper.yml up -d`; check `/api/v1/health/ready`.
4. Run `deploy/backup/backup.sh` then `deploy/backup/verify.sh`; confirm the ledger invariant passes.
5. Stop the worker to simulate a missed window; confirm an alert arrives within 1 minute.
6. Roll back by deploying the previous tag; confirm `/ops/releases` shows it.
