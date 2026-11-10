# Research: Backtest and Projection

## Projection check (Rs 20,000/month, 10 years, end-of-month contributions, effective monthly rate)
| CAGR | Monthly rate | Factor | Corpus |
|---|---|---|---|
| 12% | 0.949% | 221.9 | Rs 44.4 lakh |
| 18% | 1.389% | 304.8 | Rs 61.0 lakh |
| 25% | 1.877% | 442.9 | Rs 88.6 lakh |
| 40% | 2.844% | 982.1 | Rs 1.96 crore |
| 48% | ~3.34% | ~1,500 | ~Rs 3.0 crore |
Invested total is Rs 24 lakh. (An earlier chat note said ~47% for Rs 3 crore; the more precise figure is ~48%.)

## Owner's return thesis (to be tested, not assumed)
Expense-ratio savings ~ +1-2 pp, small-cap tilt ~ +4-6 pp (with much higher volatility and drawdowns of 40-60% historically), dip timing ~ +2-3 pp (unproven), leverage later. Backtest attribution (US4) measures each; risk-adjusted figures (max drawdown, rolling 10y XIRR range) shown beside returns.

## Methods
- XIRR: solve sum(CF_i / (1+x)^((d_i-d_0)/365)) = 0 with Brent's method.
- Idle cash: average carry / average invested.
- Average cost vs average price: weighted purchase price vs time-average price over the period (measures timing benefit).
- Overfitting controls: split by time (e.g., first 70% train, last 30% test), report both; walk-forward sweep optional; penalise parameter count in ranking; bootstrap blocks of 20 trading days.
- Decision price proxy: until intraday history exists, `close_of_day` biases toward knowing the close; blend proxy reduces but does not remove that bias, so results carry a warning.

## Decisions
| Topic | Decision | Alternatives |
|---|---|---|
| Engine reuse | Shared pure `evaluate_day` | Separate vectorised engine (parity risk) |
| Speed | Per-day loop with numpy lookups | Fully vectorised (can't express carry rules cleanly) |
| Benchmarks | 3 plus lump-sum | only plain SIP |
