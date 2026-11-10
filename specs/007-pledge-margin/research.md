# Research: Pledge and Margin

- Pledge fees per ISIN per request (Oct 2026): Fyers Rs 5+GST (unpledge free); Dhan Rs 15+GST (unpledge Rs 15+GST); Groww Rs 20; Angel One Rs 20+GST; Upstox Rs 20+GST; Zerodha Rs 30+GST. Pledging 3 ETFs once at Dhan is about Rs 53 incl. GST; charged each time, so avoid frequent pledge/unpledge.
- Exchange rules: for F&O margin, at least 50% must be cash (non-cash up to 50%); Dhan charges 0.0438%/day on cash-margin shortfall.
- ETF collateral haircut varies by instrument (broker/exchange VaR-based); smallcap/midcap ETFs usually carry higher haircuts than Nifty 50 ETFs and may be ineligible; must be read from the broker rather than assumed.
- Risk: using margin against volatile smallcap ETFs compounds drawdown; hence use fraction (default 50%) and stress test.

## Decisions
| Topic | Decision | Alternatives |
|---|---|---|
| Haircut source | Broker API/margin calculator, cached with timestamp | Hardcode (wrong) |
| Auto-pledge | Off by default | On (more fees) |
| Basket advice | Show collateral efficiency (haircut) as a screener column once known | ignore |
