# Research: SIP Dip Engine

## Domain notes
- Trading ~20 days/month; closing auction on NSE runs after 15:30, so decisions at 15:00-15:15 use continuous-session prices; orders must be placed before 15:30. ETFs can trade at premium/discount to iNAV, so premium cap protects buy price.
- Delivery costs ~0.12% of buy value regardless of broker (STT 0.1%, stamp 0.015%, exchange, GST), Dhan/Zerodha brokerage Rs 0 (see `docs/architecture/cost-comparison.md`).
- Dip definition ambiguity (user said "market is on low"): offered reference prices prev_close/open/vwap/sma_n and scopes per_etf/basket_avg/index_proxy; default `prev_close` and `per_etf`. Backtest (005) compares variants so the choice is data-driven.

## Decisions
| Topic | Decision | Alternatives |
|---|---|---|
| Carry buckets | Per-ETF under per_etf; pool otherwise | Single pool only (loses per-ETF dips) |
| Quota | remaining budget / remaining days, recomputed daily | Fixed 1/N (breaks after pull-forward) |
| Pull-forward | Within month budget only | Borrow from next month (rejected: risk) |
| Month end | Force-deploy last N days, configurable | Never force (idle cash drag) |
| Fill model | Deterministic slippage on quote | Random fills (non-replayable) |
| XIRR | Newton/Brent on dated cashflows | Approximate CAGR |
| Replay | Pure `evaluate_day` | Re-query data (non-deterministic) |

## Risks
- Free quote providers could lag at 15:00: freshness rule skips rather than guess.
- Buying every down day concentrates purchases in falling markets (catching knives); mitigated by caps, tiers, and backtest comparison against plain SIP.
