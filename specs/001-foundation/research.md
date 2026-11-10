# Research: Foundation

## Decisions
| Topic | Decision | Rationale | Alternatives |
|---|---|---|---|
| Config store | Postgres JSONB snapshots + YAML defaults | Versioning/rollback in same DB | Consul/etcd (overkill), only env (not editable) |
| Scheduler | APScheduler in worker | Simple, cron triggers, in-process | Celery/Redis (extra infra), cron (not dynamic) |
| Audit immutability | Postgres trigger raising on UPDATE/DELETE | Enforced below app | App-only convention |
| Logging | structlog JSON | Correlation ids | stdlib only |
| Calendar | NSE holiday JSON, cached, plus file override | Free, official | Paid calendar libs |
| Auth | Single-user password + signed session, API key for scripts | Minimal | OAuth (unneeded) |
| Money | Decimal / integer paise | Avoid float errors | float |

## Open items resolved
- Reload mechanism: poll, not LISTEN/NOTIFY, to keep worker simple (10s).
- Secrets at rest (broker tokens): encrypted with a key from env (`APP_SECRET_KEY`), Fernet.
- Static IP: out of scope for foundation; surfaced as checklist item in Settings.
