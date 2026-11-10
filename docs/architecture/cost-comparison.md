# Broker and API Cost Comparison (checked 20 Oct - 9 Nov 2026)

Sources: onetradejournal.com/trading-apis/algo-trading-charges, zentrader.in/learn/broker-charges, dhan.co/pricing, letsthinkwise.com/pledge-shares-charges, elitealgo.in/algo-trading-broker-api-india. Prices change; re-verify before going live.

| Broker | ETF delivery brokerage | Order API | Live/historical data | DP charge/sell | Demat AMC | Pledge/ISIN | Daily token |
|---|---|---|---|---|---|---|---|
| Dhan | Rs 0 | Free | Rs 499 + tax/mo (Data API) | Rs 14.75 | Rs 0 | Rs 15 + GST (unpledge also Rs 15) | 24h, TOTP automatable |
| Zerodha | Rs 0 | Free (Personal) | Rs 500/mo (Connect) | Rs 15.34 | Rs 300 + GST after yr 1 | Rs 30 + GST | Manual login, expires 6 AM |
| Groww | 0.1% or Rs 20, min Rs 5 | Free trial; paid for data | Rs 499/mo + 18% GST (or Rs 4,999/yr) | Rs 23.60 | Rs 0 | Rs 20 | Daily approval |
| Angel One | 0.1% or Rs 20, min Rs 5 | Free | Free | Rs 23.60 | after yr 1 | Rs 20 + GST | TOTP |
| Upstox | Rs 20 | Free (Rs 10/API order promo) | Free | Rs 23.60 | after yr 1 | Rs 20 + GST | OAuth, semi-manual |
| Fyers | 0.3% or Rs 20 | Free | Free | Rs 14.75 | Rs 0 | Rs 5 + GST | Daily OAuth |

## Statutory (same everywhere, delivery)
STT 0.1% buy and sell; stamp duty 0.015% buy; NSE transaction ~0.003%; SEBI Rs 10/crore; GST 18% on brokerage+exchange+SEBI. About 0.12% of a buy; ~Rs 48 on Rs 40,000.

## Recommendation
Orders: Dhan. Data: Angel One / Fyers / Upstox free APIs + NSE/AMFI EOD. Zerodha stays a supported alternate. Groww rejected for the SIP (per-order brokerage plus API fee: roughly Rs 300-900/month extra).

## Static IP
Since 1 Apr 2026 API order placement needs a registered static IP (reads/websocket do not). Required for live mode only.
