# Quickstart: Backtest and Projection (target)

1. Stack up with 5+ years of ETF bars (002).
2. Projection: `POST /api/v1/projections` `{"monthly_inr":20000,"years":10,"cagr_scenarios":[0.12,0.18,0.25,0.40],"target_corpus_inr":30000000}`; expect pre-tax ~Rs 44.4L, 61.0L, 88.6L, 1.96Cr and required CAGR 48.2%. The 12% case is about Rs 41.9L after the v1 tax estimate.
3. Backtest: `POST /api/v1/backtests` with three ETFs, dates, budget 30,000, default dip rules, strategies `[dip_sip, daily_sip, fixed_day_sip, lump_sum]`.
4. Open Backtests page: equity curves, XIRR/MaxDD/average-cost table, buy-day heatmap, decision-price-proxy warning.
5. Run a sweep over `min_drop_pct` and `force_deploy_last_n_days`; check out-of-sample column.
6. Tests: `pytest backend/tests/unit/backtest` (synthetic V-shape and sawtooth fixtures; parity test with spec 003 decisions).
