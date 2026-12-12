# Data Model: Strategy Lab

Schema: `strategy` for every table below (ADR-007). May reference `etf`, `app`.

## strategies
id; name; family; template_key null; created_at; archived bool.
## strategy_versions
id; strategy_id; version int; definition jsonb (schema in plan); summary text; created_at; hash. UNIQUE(strategy_id, version).

## strategy_backtests
id; strategy_version_id; date_from; date_to; data_source; cost_schedule_id; slippage_model jsonb; seed; status; metrics jsonb (win_rate, avg_win_r, avg_loss_r, expectancy_r, expectancy_ci, profit_factor, max_dd, sharpe, longest_loss_streak, worst_day, monthly_table, risk_of_ruin); oos_metrics jsonb; created_at.
## strategy_bt_trades
backtest_id; ts_entry; ts_exit; legs jsonb; pnl_paise; r_multiple; charges_paise; reason_exit.

## deployments
id; strategy_version_id; mode enum(paper, live); status enum(active, paused, halted, stopped); lots_multiplier; started_at; ended_at; gate_evidence jsonb; capital_basis enum(deployed, total, margin).
## deployment_trades
id; deployment_id; legs jsonb; entry_ts; exit_ts; pnl_paise; r_multiple; charges_paise; order_ids jsonb.
## daily_pnl
deployment_id; date; pnl_paise; pnl_pct; trades; halted_reason null.

## risk_events
id; ts; deployment_id null; type enum(daily_stop, daily_target_lock, weekly_halt, monthly_halt, margin_hard_limit, blackout, max_trades, kill_switch, spread_filter); detail jsonb; action_taken.

## execution_log
id; ts; deployment_id; tick jsonb (inputs); conditions jsonb (name, value, threshold, result); decision enum(enter, hold, exit, skip, blocked); reason text.

## strategy_portfolios
id; name; members jsonb (deployment ids, weights).

## instrument_master
id; exchange; symbol; underlying; expiry; strike; option_type; lot_size; tick_size; as_of.

## intraday_history (parquet; catalog table)
dataset; instrument_id; date; path; rows; source.
