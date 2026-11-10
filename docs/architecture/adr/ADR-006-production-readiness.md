# ADR-006: Production readiness (resilience, security, caching, delivery)

Status: Accepted

## Context
The system will eventually place real orders. Failures must be safe (no double orders, no guessing), and operations must be repeatable. It is single-user and runs one daily decision, so horizontal-scale tooling is out of scope.

## Decisions

### Resilience (all external calls: brokers, data providers, Jev, notifiers)
- **Timeouts** on every call (config `resilience.timeout_sec` per provider).
- **Retries**: bounded, exponential backoff with jitter, only for idempotent/safe calls. Order placement retries only with the same client order id and after querying order status first.
- **Rate limiting (outbound)**: token bucket per provider honouring documented limits (`ratelimit.providers.*`).
- **Circuit breaker** per provider: closed -> open after `failure_threshold` consecutive failures within `window_sec`; open for `cooldown_sec`; half-open probe with `probe_calls`. State persisted in `provider_status` and shown in UI.
- **Fallback**: ordered provider list for market data; broker has no silent fallback (open breaker = no orders + alert).
- **Fail safe**: stale data or open breaker -> decision `SKIP_DATA`, logged and notified; never guess a price.
- **Idempotency**: unique `(plan, trading_date)` decisions; unique client order id `(decision_id, etf, attempt)`; job runs unique per `(job, trading_date)`.

### Security
- Authentication: Argon2id password hash; HttpOnly, Secure, SameSite=Strict session cookie; idle and absolute timeouts; login rate limit with lockout/backoff; optional TOTP 2FA (`auth.totp_enabled`, default off in paper, recommended before live).
- Authorization: single owner role in v1; optional `viewer` role (read-only) behind `auth.viewer_enabled`. Trading safeguards (kill switch, live checklist, typed confirmation) are the effective authorization for money-moving actions and are enforced server-side in `GuardedBroker`.
- Secrets in env/secret store only; broker tokens encrypted at rest (Fernet key from env); redaction in logs/audit; dependency and secret scanning in CI.
- Inbound rate limiting on login and mutating endpoints at the reverse proxy and in-app.
- CORS restricted to the web origin; security headers via the proxy; all traffic HTTPS in live deployments.

### Caching
- In-process TTL caches for config, calendar, metric registry, latest screener metrics (`cache.ttl_*`). No Redis in v1 (single API instance). Decision-time quotes are never cached beyond `dip_rules.require_fresh_quote_sec`. Re-evaluate Redis only if multiple API instances are introduced.

### Load balancing and scaling
- Not required. A reverse proxy (Caddy/Nginx) terminates TLS and applies rate limits. Exactly one worker instance runs scheduled jobs; a DB advisory lock enforces single-leader execution so an accidental second worker cannot double-trade.

### Delivery and operations
- Git: branch per spec, protected `main`, PR + CI required, conventional commits, semver tags.
- CI (GitHub Actions): lint, type-check, unit + contract tests, migration check (upgrade/downgrade on a fresh DB), frontend build/tests/a11y, Docker build, dependency and secret scan.
- CD: tagged images; environments local -> paper server -> live; rollback by redeploying previous tag; DB migrations backward compatible for one release.
- Backups: daily PostgreSQL dump + WAL/PITR if hosted; retention 30 daily/12 monthly; monthly restore drill.
- Observability: JSON logs with correlation id, health/readiness endpoints, metrics (job outcome, decision latency, provider errors, breaker state), alerts to Telegram/email on missed windows, breaker open, token refresh failure, replay mismatch, ledger invariant failure.
- Runtime: Docker health checks, restart policies, graceful shutdown (finish or safely cancel in-flight order placement; never leave a half-placed batch unrecorded).

## Consequences
- Extra work in 001 (resilience toolkit) and a new spec 009-platform-ops for CI/CD, backups, observability.
- New config groups `resilience`, `ratelimit`, `cache`, `auth` (see config-reference).
- Load balancer, service mesh, Redis, message queue deliberately deferred.
