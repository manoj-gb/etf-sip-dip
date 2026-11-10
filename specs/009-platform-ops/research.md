# Research: Platform Operations

## Decisions
| Topic | Decision | Alternatives |
|---|---|---|
| CI | GitHub Actions | self-hosted runners (needless) |
| Edge | Caddy (automatic HTTPS, simple config) | Nginx (more manual), cloud LB (cost, not needed) |
| Load balancing | None; single worker with advisory lock | LB + multiple API replicas (no load to justify) |
| Metrics | prometheus-client text endpoint + in-app status page | full Prometheus/Grafana now (extra containers) |
| Backups | pg_dump nightly + verified restore | managed DB (cost), WAL archiving (later) |
| Secrets | env/secret store, scanned in CI | Vault (overkill) |
| Deploy | Tagged images, compose, rollback by tag | Kubernetes (overkill) |

## Alert catalogue
Missed decision window; breaker open > N minutes; token refresh failed; replay MISMATCH; ledger invariant failed; backup older than 26h; disk > 80%; clock drift; unexpected second worker; live mode enabled/disabled (informational).

## Risks
- Free provider terms can change; breaker + alerts reduce blast radius.
- Home-server uptime: prefer VPS for live; paper can run anywhere.
