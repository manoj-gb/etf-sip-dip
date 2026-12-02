# Current operating cost (foundation only)

What you are running **today** after `001-foundation`. Nothing for screener, live brokers, paid market data, or Strategy Lab is included here. Those are not connected yet.

Broker fee tables for a future live setup live in [architecture/cost-comparison.md](architecture/cost-comparison.md). Ignore that file for “what am I paying now.”

## Summary

| Item | In use now? | Typical cost now |
|---|---|---|
| INSIDER API + worker + placeholder web (Docker on your PC) | Yes | ₹0 (your machine / electricity) |
| PostgreSQL (Aiven `defaultdb`) | Yes | **Check your Aiven plan** in the Aiven console (free trial / free tier / paid) |
| Telegram bot alerts | Yes (if configured) | ₹0 |
| Discord webhook alerts | Yes (if configured) | ₹0 |
| Gmail SMTP alerts | Yes (if configured) | ₹0 (normal personal Gmail limits) |
| NSE holiday URL | Yes (calendar) | ₹0 |
| Paper broker | Yes | ₹0 (no real orders) |
| Angel / Fyers / Upstox / Dhan / Kite live APIs | No | ₹0 — not wired |
| Paid market-data subscriptions | No | ₹0 |
| Cloud host for the API (VPS, etc.) | No | ₹0 — API runs locally in Docker |
| Domain / HTTPS / reverse proxy in prod | No | ₹0 |

**Bottom line:** product code paths that place real trades or buy data are off. Recurring paid cost, if any, is only whatever **Aiven** bills for the Postgres service you created. Everything else in the current stack is free.

## Detail

### Running on your machine
`docker compose up` starts `api`, `worker`, and `web`. No Compose Postgres service. Cost is local compute only.

### Aiven Postgres
`DATABASE_URL` / `DATABASE_URL_SYNC` point at Aiven. Schema for foundation is already applied. Open the Aiven project billing page to see the exact plan (trial vs free vs paid). This doc does not guess that amount.

### Alerts
Telegram, Discord, and Gmail SMTP use free consumer channels. Empty credentials mean that channel is skipped.

### Trading / data
Orders go through `PaperBroker` only. No brokerage, STT, or DP charges apply to simulated fills. Quote providers listed in config are names only; no paid data feed is called.

### Not part of product cost
`memgraph-platform/`, Cursor, Spec Kit, and local Python venvs are developer tooling, not the SIP product runtime.

## When this doc should change
Update this file when you add a paid cloud host, a paid Aiven plan, a real broker, or a paid data API. Until then, keep the list limited to what is actually running.
