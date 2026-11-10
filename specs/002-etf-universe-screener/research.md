# Research: ETF Universe and Screener

## Reference products
Tickertape ETF screener columns: market cap/AUM, price, 1D/1M/1Y returns, volatility vs Nifty, expense ratio, 1M/3M volume, 5Y CAGR, beta, alpha, Sharpe, SMAs (10/50/100/200), tracking error; prebuilt screens; MCP `screen_etfs` filters by AUM, expense ratio, returns, yield, category. Tickertape's checklist for picking ETFs stresses tracking error, liquidity, AUM and expense ratio. We adopt all and add premium to iNAV, dip frequency and traded value.

## Data sources
| Data | Source | Frequency | Fallback |
|---|---|---|---|
| ETF list, ISIN | NSE ETF list / instrument master | daily | broker instruments |
| OHLCV | NSE bhavcopy | daily 18:30 | Angel/Fyers history |
| iNAV/NAV | AMC/NSE iNAV, AMFI NAV (EOD) | intraday / daily | NAV from AMFI |
| Expense ratio, AUM, AMC | AMFI/AMC factsheets | monthly | manual override |
| Index history (TRI/price) | niftyindices.com | daily | manual CSV |

## Metric formulas (daily data, 252 trading days/year)
- Return(period) = P_t / P_{t-n} - 1 (adjusted close). CAGR = (P_t/P_{t-N})^(1/years) - 1.
- Volatility = stdev(daily log returns) * sqrt(252).
- Beta = cov(r_etf, r_bench)/var(r_bench); Alpha (Jensen, annual) = R_etf - [Rf + beta (R_bench - Rf)].
- Sharpe = (mean(r) - Rf/252)/std(r) * sqrt(252); Sortino uses downside deviation below Rf/252.
- Max drawdown = min over t of (P_t / running max - 1).
- Tracking difference = ETF return - index TRI return over period. Tracking error = stdev(r_etf - r_index) * sqrt(252).
- Premium/discount = (LTP - iNAV)/iNAV.
- Liquidity: average daily traded value (price x volume) over 1M/3M; spread proxy = (high-low)/close median.
- Distance from SMA_n = P/SMA_n - 1; 52w position = (P - low52)/(high52 - low52).
- Dip frequency (new) = share of last N days where 15:00 price < prev close (needs intraday snapshot; approximated from close < prev close until intraday history exists).

## Decisions
- Use adjusted close for returns; store raw and adjusted.
- Minimum history for each metric; otherwise null with reason code (`insufficient_history`).
