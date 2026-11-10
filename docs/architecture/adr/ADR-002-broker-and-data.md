# ADR-002: Dhan for orders, free APIs for market data

Status: Accepted (revisit when live mode is enabled)

## Context
Costs checked Oct-Nov 2026 (see `cost-comparison.md`). The SIP places roughly 2-3 ETF delivery orders on buy days. Zerodha needs Rs 500/month for data and a manual daily login; Groww charges delivery brokerage and Rs 499/month + GST for data.

## Decision
- Orders: `DhanBroker` (Rs 0 ETF delivery brokerage, free order API, TOTP token renewal, lowest pledge/DP fees). `PaperBroker` is default. `KiteBroker` and `GrowwBroker` adapters stay specified as alternates.
- Prices: free providers (Angel One SmartAPI, Fyers, Upstox) via `MarketDataPort` with ordered fallback; NSE bhavcopy/AMFI/niftyindices for end-of-day, expense ratio and index history.
- Broker cost schedules are data (`broker_cost_schedules`), so switching broker is configuration.

## Consequences
- No data subscription fee. Free providers may rate-limit or change terms: fallback chain and EOD fallback required; a decision with no fresh quote is skipped and logged, never guessed.
- Static IP required for live orders (since 1 Apr 2026).
- Dhan token lifetime is 24h; a token-refresh job runs before market open and alerts on failure.
