# Research: Backtest and Projection

## Projection check (Rs 20,000/month, 10 years, end-of-month contributions, effective monthly rate)
| CAGR | Monthly rate | Factor | Corpus |
|---|---|---|---|
| 12% | 0.949% | 221.9 | Rs 44.4 lakh |
| 18% | 1.389% | 304.8 | Rs 61.0 lakh |
| 25% | 1.877% | 442.9 | Rs 88.6 lakh |
| 40% | 2.844% | 982.1 | Rs 1.96 crore |
| 48% | 3.321% | 1,488.2 | Rs 2.98 crore |

Invested total is Rs 24 lakh. Rs 3 crore pre-tax needs 48.15% CAGR (shown in the spec as 48.2%). An earlier note of ~47% was low; 48% itself lands at Rs 2.98 crore, not Rs 3 crore.

## Tax estimate (FR-015)
One full redemption at the horizon. Equity-oriented ETF, STT paid. Contribution `i` (0 is the first month) grows for `n - 1 - i` months under the ordinary-annuity FV above. Holding months greater than 12 are LTCG; the rest are STCG. `tax = (stcg_rate × STCG + ltcg_rate × max(0, LTCG − exemption)) × (1 + cess_rate)`. No surcharge. Defaults: 20%, 12.5%, Rs 1,25,000, 12 months, cess 4%. Those match equity-oriented fund rates for tax year 2026-27 (Income-tax Act, 2025 s.198; Finance Act 2026 left the 12.5% rate and Rs 1.25 lakh threshold unchanged). They are config, so a later change does not need a code edit. The Rs 1.25 lakh exemption is assumed unused by any other gain that year.

Fixture, Rs 20,000/month, 10 years, 12%, no step-up, defaults above: pre-tax Rs 44,38,601; LTCG Rs 20,23,271; STCG Rs 15,330; tax Rs 2,49,964; after-tax Rs 41,88,637.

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
| Attribution step 1 | Configurable; default plain SIP in Nifty 50 | A fixed active-fund proxy |
| Short history | Truncate. Index proxy only if `index_proxy_enabled` (default off), and flag it | Always extend with an index |
| Projection tax | Simple end-of-horizon equity gains estimate beside pre-tax (FR-015). No surcharge | Pre-tax only, or a full tax return |
