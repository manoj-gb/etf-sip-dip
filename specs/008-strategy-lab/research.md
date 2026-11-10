# Research: Strategy Lab

## Algorooms reference (algorooms.com; UX case study vinitchaudhary.in)
- No-code builder with strategy templates; time-based and indicator-based strategies; legs with expiry, strike, order type; indicators RSI, MACD, VWAP, Supertrend, MA/golden crossover, Bollinger Bands, ADX; "Wait and Trade", 9:20 straddle; stop-loss, take-profit, trailing stop, profit locking; backtest scorecard with benchmark/previous-run comparison; simulator gate between passing backtest and live; paper/forward test then deploy; execution log "why an order did or did not trigger"; strategy portfolio mixing; broker-wise reports.
- Adopted: guided blocks with advanced layer, scorecard, simulator gate, execution log, strategy portfolio.

## Catalogue (parameterised templates)
| Family | Template | Key parameters |
|---|---|---|
| Time-based options | 9:20 short straddle/strangle | entry time, strike offset, per-leg SL%, combined target/SL, re-entry count, exit time |
| | Wait-and-trade | trigger % move from reference, direction |
| | Expiry-day premium sell | entry window, hedge distance |
| Defined-risk options | Iron condor / iron fly | short delta or ATM+-N, wing width, SL/target on net premium |
| | Credit/debit spreads | direction filter, width |
| | Calendar spread | expiries |
| Indicator intraday | Opening Range Breakout | range minutes, buffer, SL at range opposite, target R |
| | Supertrend | period, multiplier, timeframe |
| | EMA 9/21 crossover | periods, filter ADX |
| | MACD crossover | 12/26/9 |
| | RSI mean reversion | period, thresholds |
| | Bollinger squeeze breakout | period, std, bandwidth percentile |
| | VWAP reversion | deviation %, time stop |
| | ADX trend filter | threshold (as filter for others) |
| ML-assisted | Regime switch | classifier from 004 enables/disables templates |

Prefer defined-risk structures for leveraged capital; naked short options are off by default (`allow_naked_short=false`).

## Expectancy and the 1% / 3% idea
- Per-trade R multiple: risk 1, reward 3 (1:3). Break-even win rate before costs = 1/(1+3) = 25%; with cost c (in R units) break-even = (1 + c)/(1 + 3) = 25% + c/4.
- Owner's example: 50% win at 1:3 -> expectancy = 0.5x3 - 0.5x1 = +1.0R per trade (very large). In practice, win rate falls as the target widens, and stops get hit more often; typical 1:3 intraday systems win 25-40%. The scorecard computes the true value rather than assuming 50%.
- Equal win/loss sizes (1%/1%): 20 days with 3 more wins than losses yields +3% (the owner's example) only before costs; with costs of ~0.1-0.2R per round trip across 20 trades, a 3-win edge shrinks by 2-4R.
- Note "1% of capital" daily limit is relative to capital used; using Rs 3 lakh collateral at 1% = Rs 3,000 loss cap/day. Clarify in the builder whether limits refer to deployed capital, total capital or margin.
- Risk of ruin via Monte Carlo resampling of historical trade R-multiples (10,000 paths), reporting probability of hitting weekly/monthly halts and a 20% drawdown.

## Validation gate rationale
Overfitting is the main failure mode: require out-of-sample, walk-forward, paper tolerance, and small initial size; rank strategies by expectancy CI lower bound, not point estimate.

## Data
Options history and 1-minute bars are paid or limited at most brokers (Dhan Data API Rs 499/month; Groww Rs 499/month; Zerodha Rs 500/month); decision deferred to build time (ADR). Fyers/Angel offer free intraday history with limits.

## Charges for options (reference)
Brokerage Rs 20/order (Dhan); STT on sell side premium; exchange transaction charge on premium; SEBI Rs 10/crore; stamp on buy; GST 18% on brokerage+exchange+SEBI. Exact current rates must be stored in `broker_cost_schedules` at build time.

## Decisions
| Topic | Decision | Alternatives |
|---|---|---|
| Strategy format | Versioned JSON schema + block UI | Python plugin strategies (harder to validate/audit) |
| Backtest engine | Event-driven on 1-min bars | Daily bars (not valid for intraday) |
| Naked shorts | Disabled by default | Allowed (tail risk) |
| Live gate | Hard-coded in domain service | UI-only check |
