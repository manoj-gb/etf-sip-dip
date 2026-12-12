# Data Model: Backtest and Projection

Schema: `backtest` for every table below (ADR-007). May reference `etf`, `sip`, `app`.

## backtest_runs
id; created_at; name; status(queued, running, done, failed); config_snapshot jsonb (etfs, weights, dates, budget, dip_rules, cost_schedule_id, decision_price_proxy, fill_model, seed); data_window jsonb; progress numeric; error text null.

## backtest_results
run_id PK; strategy enum(dip_sip, daily_sip, fixed_day_sip, lump_sum, equal_weight_hold); metrics jsonb (xirr, cagr, total_invested, final_value, max_drawdown, vol, sharpe, sortino, avg_cost, avg_price, idle_cash_pct, charges, buy_days, worst_month); equity_curve jsonb; cashflows jsonb; per_etf jsonb. Key (run_id, strategy).

## backtest_trades
run_id; strategy; date; etf; qty; price; amount; charges; reason.

## sweeps
id; base_run_config jsonb; grid jsonb; split jsonb (train_end); status; created_at.
## sweep_cells
sweep_id; params jsonb; in_sample jsonb; out_of_sample jsonb; rank_in_sample int; degradation numeric.

## attribution_results
run_id; step enum(reference, low_cost_etf, smallmid_tilt, dip_timing, leverage_future); xirr; increment; ci_low; ci_high.

## projections
id; created_at; inputs jsonb(monthly, years, cagr_scenarios[], step_up_pct, target_corpus); outputs jsonb(curves, table, required_cagr).

Relationships: results/trades/attribution -> backtest_runs; sweep_cells -> sweeps.
