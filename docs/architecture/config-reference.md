# Configuration Reference

Resolution: defaults -> `config/config.yaml` -> `.env` (secrets only) -> DB override (Settings UI). Every key below is editable unless marked (env). Times are `HH:MM` in `market.timezone`; all are validated (e.g., `decision_window_start < decision_window_end <= order_cutoff <= market.close`).

## market
| Key | Type | Default | Meaning |
|---|---|---|---|
| timezone | str | Asia/Kolkata | Scheduling/display zone |
| open | time | 09:15 | Session open |
| close | time | 15:30 | Session close |
| holiday_url | str | NSE holiday-master | Fetched daily by the worker and stored in `app.trading_calendar`. Holidays are data in the database, never in config or code |
| holiday_referer | str | NSE holidays page | Header NSE expects |
| holiday_user_agent | str | browser UA | Header NSE expects |
| holiday_segment | str | CM | NSE segment used (CM = cash market) |
| holiday_retry_sec | int | 300 | Wait before retrying a failed fetch. With no holidays for the current year, trading jobs skip and alert (ADR-006) |
| holiday_overrides | list[date] | [] | Emergency extra closed dates; normally empty |
| special_sessions | list | [] | Muhurat etc: date, open, close |

## sip
| Key | Type | Default | Meaning |
|---|---|---|---|
| monthly_budget_inr | int | 30000 | Budget per calendar month |
| plan_start / plan_end | date | today / null | Active range |
| quota_mode | enum | equal_per_trading_day | Only `equal_per_trading_day` is implemented. `front_loaded` and `custom_weights` are rejected |
| quota_custom_weights | list[float] | [] | Per trading-day weights |
| rollover_unspent_month_end | bool | false | Carry unspent into next month instead of forcing deploy |

## basket
Plan symbols and weights live on `sip_plans` / `plan_allocations`. The screener basket draft seeds a new plan. `etfs` here is optional and empty by default.

| Key | Type | Default | Meaning |
|---|---|---|---|
| etfs | list | [] | Optional default legs. Target weights must sum to 1 when the list is not empty |
| default_min_weight / default_max_weight | float | 0.1 / 0.6 | Bounds used when a plan leg omits its own, widened to include the target |
| rebalance_tilt | float | 0.5 | 0 = pure target split, 1 = full catch-up to underweight |
| tolerance_band | float | 0.05 | No tilt inside band |

## schedule (all editable)
| Key | Default | Job |
|---|---|---|
| calendar_sync | 06:00 | Fetch NSE holidays into the database. Runs every day |
| token_refresh | 08:30 | Broker token renew/check |
| pre_check | 14:45 | Data/broker/config health, calendar check |
| decision_window_start | 15:00 | Earliest decision |
| decision_window_end | 15:15 | Latest decision/first order |
| order_cutoff | 15:20 | Cancel unfilled orders |
| reconcile | 15:45 | Fills, charges, ledger |
| eod_data | 18:30 | Bhavcopy, iNAV, index close |
| outcome_labelling | 19:00 | Label past predictions |
| retrain | Sun 10:00 | Model retraining cron |
| metrics_refresh | 19:30 | Screener metrics |
| retry_interval_min | 2 | Decision retry gap if data stale |
| max_retries | 3 | Per window |
| missed_window | skip | `skip` or `run_late_until` when a job fires after its time |
| run_late_until | 16:00 | Latest time to run a missed job when policy is `run_late_until` |
| config_poll_sec | 10 | How often the worker checks for a new config version |
| calendar_jobs | daily market jobs | Job names that run only on trading days |

## dip_rules
| Key | Type | Default | Meaning |
|---|---|---|---|
| reference_price | enum | prev_close | `prev_close`, `open`, `vwap`, `sma_n` |
| sma_n | int | 5 | If reference = sma_n |
| min_drop_pct | float | 0.0 | Down-day threshold (price below reference by >= this) |
| scope | enum | per_etf | `per_etf`, `index_proxy`, `basket_avg` |
| max_premium_to_inav_pct | float | 0.5 | Skip ETF if premium higher |
| graded_tiers | list | [{drop:0,deploy:1.0},{drop:2,deploy:1.0,pull_forward:0.5}] | Deploy fraction and pull-forward of future quota |
| max_deploy_per_day_inr | int | null | Cap |
| max_carry_inr | int | null | Cap on accumulated carry |
| force_deploy_last_n_days | int | 2 | Month-end force deploy |
| min_order_value_inr | int | 500 | Skip legs below |
| require_fresh_quote_sec | int | 120 | Max quote age |
| min_quotes | int | 1 | `basket_avg` skips the day when fewer ETFs are usable |

## execution
| Key | Default | Meaning |
|---|---|---|
| order_type | limit | `limit`, `market` |
| limit_offset_bps | 10 | Offset above LTP for buys |
| product | CNC | Delivery |
| cancel_unfilled_at_cutoff | true | |
| reprice_attempts | 2 | Limit re-pricing attempts |
| whole_units_only | true | Leftover returns to carry |

## ml
| Key | Default | Meaning |
|---|---|---|
| enabled_models | [baseline_always, baseline_dip, logreg, hgb, xgb, lgbm, ensemble, jev] | |
| mode_per_model | shadow | `off`/`shadow`/`gating` |
| horizon_days | 5 | Label horizon |
| label_threshold_pct | 0.0 | Up if return > threshold |
| label_multiclass | false | Binary labels. True adds a flat band |
| gate_min_prob | 0.45 | Block buy below this (gating) |
| gate_vote_rule | majority | `any`, `majority`, `all` among gating models |
| promotion_min_days / min_samples | 60 / 100 | |
| promotion_metric | f1 | Compared against baselines |
| promotion_max_calibration_gap | 0.1 | Largest bin gap allowed before promotion is refused |
| explain_top_n | 8 | Features listed for one prediction |
| explain_method | auto | `auto` uses SHAP for trees when installed, otherwise permutation |
| psi_bins | 10 | Bins in the population stability comparison |
| psi_alert | 0.25 | Flag a feature when PSI is above this |
| psi_recent_days / psi_reference_days | 30 / 90 | Recent window and the window before it |
| jev_model | jev-1.13.0 | Pinned System One model. A mismatch abstains |
| jev_daily_call_budget | 50 | Calls allowed on one trading day |
| jev_min_confidence | 0.2 | Lower confidence abstains |
| jev_base_url | https://api.typesafe.ai | System One API root |
| jev_inr_per_million_input_tokens | 0 | Input-token price used for the usage cost |
| ratelimit.providers.jev | 2/s, burst 10 | Outbound Jev calls |
| train_lookback_years | 8 | |
| calibration_bins | 10 | Reliability diagram bins |
| bootstrap_samples | 1000 | Decision-value interval resamples |
| bootstrap_seed | 42 | Seed for that interval |
| min_history_days | 200 | Rows before a feature vector counts as complete |
| test_days | 60 | Walk-forward test window |
| embargo_days | 5 | Gap between train and test, so a label cannot see a test price |
| min_train_days | 252 | Labelled days before the first test window |
| calibration_days | 20 | Train-fold tail used to calibrate the ensemble |
| probability_threshold | 0.5 | Predicted up when probability is at least this |
| logreg_c | 1.0 | Inverse regularisation for logistic regression |
| learning_rate | 0.1 | |
| n_estimators | 50 | Boosting rounds |
| max_depth | 3 | |
| depth_grid | [3] | Depths scored by validation Brier inside the train fold |
| ensemble_weights | 0.25 each of logreg, hgb, xgb, lgbm | |
| artifact_dir | data/models | Content-addressed model files |
| features.feature_set_version | v1 | |
| features.return_days | [1, 3, 5, 10, 20] | |
| features.rsi_period | 14 | |
| features.macd_fast / macd_slow / macd_signal | 12 / 26 / 9 | |
| features.bollinger_period / bollinger_std | 20 / 2 | |
| features.atr_period | 14 | |
| features.sma_windows | [10, 50, 200] | |
| features.week52_days | 252 | |
| features.vol_windows | [10, 20] | |
| features.volume_z_window | 20 | |
| features.relative_strength_days | 20 | |

## broker / data
| Key | Default | Meaning |
|---|---|---|
| broker.active | paper | `paper`, `dhan`, `kite`, `groww` |
| broker.cost_schedule | dhan | Selects `broker_cost_schedules` row |
| broker.dhan_base_url | https://api.dhan.co/v2 | Dhan API root (sandbox or production) |
| paper.slippage_bps | 5 | Paper fill is the quote plus this many basis points |
| paper.partial_fill_prob | 0 | Chance a paper fill is half size. 0 fills the whole order |
| paper.seed | 1 | Makes a partial fill repeatable |
| data.quote_providers | [angel, fyers, upstox, nse_eod] | Ordered fallback |
| data.rate_limit_per_sec | provider-specific | |
| data.india_vix_file | empty | Saved `date,close` file. Empty leaves VIX features unset |
| data.fii_dii_file | empty | Saved `date,fii_net_inr,dii_net_inr` file. Empty leaves flow features unset |

## screener
| Key | Default | Meaning |
|---|---|---|
| benchmark_index | Nifty 50 | Beta and alpha benchmark |
| risk_free_rate | 0.065 | Annual rate as a decimal string |
| trading_days_per_year | 252 | Annualisation sessions |
| liquidity_floor_inr | 10000000 | Thin-liquidity flag, rupees |
| stale_after_hours | 36 | Banner after this age, or after a failed ingest |
| compare_limit | 4 | Maximum symbols in one comparison |
| data_dir | empty | Saved NSE/AMFI/index files. Empty does not call those sites |
| dip_frequency_method | close_vs_prev_close | `close_vs_prev_close` or `intraday_vs_prev_close` |
| cap_benchmark_terms | [Smallcap, Midcap] | Underlying Key search terms for the liquid cap screens |
| (env) DHAN_CLIENT_ID, DHAN_TOTP_SECRET, ANGEL_*, FYERS_*, UPSTOX_*, TYPESAFE_API_KEY | | Secrets |

## risk
| Key | Default | Meaning |
|---|---|---|
| mode | paper | `paper`/`live` (live needs checklist + typed confirmation) |
| kill_switch | false | Immediate stop of all order placement |
| max_orders_per_day | 6 | |
| max_inr_per_day | 100000 | |
| max_single_order_inr | 50000 | |
| live_min_paper_days | 30 | Checklist input |
| paper_days_completed | 0 | Paper days counted toward the checklist |
| static_ip_registered | false | Checklist input (operator sets after broker registration) |
| kill_switch_tested | false | Checklist input |
| live_confirmation_phrase | ENABLE LIVE | Typed confirmation required to switch to live |

## notifications
| Key | Default | Meaning |
|---|---|---|
| channels | [telegram, discord] | `telegram`, `email`, `discord`. Discord needs `DISCORD_WEBHOOK_URL` in `.env` |
| events | decision, order, fill, error, model_promotion, config_change | |
| quiet_hours | null | |

## backtest (spec 005)
Loaded from `config/config.yaml` through the config models.

| Key | Type | Default | Meaning |
|---|---|---|---|
| decision_price_proxy | enum | close_of_day | `close_of_day`, `open_close_blend`, `intraday`. Close is used, with a warning, until intraday history exists |
| open_close_blend | float | 0.5 | `x` in `open + x*(close-open)` when the proxy is `open_close_blend` |
| degradation_warn_pp | float | 1.0 | Warn when out-of-sample XIRR is worse than in-sample by more than this many percentage points |
| bootstrap_block_days | int | 20 | Trading days in one block-bootstrap block |
| bootstrap_samples | int | 1000 | Bootstrap resamples for attribution intervals |
| bootstrap_seed | int | 42 | Seed for that resampling |
| projection_cagr_scenarios | list[float] | [0.12, 0.18, 0.25, 0.40] | Default CAGR scenarios on the projection page |
| rolling_window_years | int | 10 | Window for the historical SIP XIRR strip |
| attribution_reference | str | nifty50 | Series for attribution step 1 (plain SIP) |
| index_proxy_enabled | bool | false | When false, a short ETF history is truncated. When true, an index proxy may extend it and the result is flagged |
| fixed_sip_day | int | 1 | Calendar day of the fixed-day monthly SIP benchmark |
| tax.stcg_rate | float | 0.20 | Equity STCG rate on a full redemption at the horizon |
| tax.ltcg_rate | float | 0.125 | Equity LTCG rate above the exemption |
| tax.ltcg_exemption_inr | int | 125000 | Annual LTCG exemption assumed unused by other gains |
| tax.ltcg_holding_months | int | 12 | Holding longer than this is LTCG |
| tax.cess_rate | float | 0.04 | Health and education cess on the tax. Surcharge is not applied |

Rates match equity-oriented funds for tax year 2026-27 (Income-tax Act, 2025 s.198). Change the config values when the law changes.

## strategy_lab (future, spec 008)
| Key | Default | Meaning |
|---|---|---|
| unlock_holdings_inr | 300000 | Threshold to unlock |
| collateral_use_fraction | 0.5 | Max share of collateral margin used |
| daily_stop_pct / daily_target_pct | 1.0 / 3.0 | Per-day loss/profit lock |
| weekly_dd_halt_pct / monthly_dd_halt_pct | 3 / 6 | |
| max_trades_per_day | 3 | |
| no_new_entries_after | 14:45 | |
| square_off_time | 15:15 | |
| event_blackout_dates | [] | |

## resilience
| Key | Type | Default | Meaning |
|---|---|---|---|
| timeout_sec.default / per provider | float | 8 | Request timeout |
| retry.max_attempts | int | 3 | Safe calls only |
| retry.backoff_base_ms / backoff_max_ms | int | 500 / 8000 | Exponential backoff with jitter |
| breaker.failure_threshold | int | 5 | Consecutive failures to open |
| breaker.window_sec | int | 120 | Failure window |
| breaker.cooldown_sec | int | 60 | Open duration before probe |
| breaker.probe_calls | int | 1 | Half-open probes |
| on_stale_data | enum | skip_and_alert | skip_and_alert only in live mode |

## ratelimit
| Key | Default | Meaning |
|---|---|---|
| providers.<name>.per_sec / burst | provider-specific | Outbound token bucket |
| api.login_per_min | 5 | Inbound login attempts per IP |
| api.write_per_min | 60 | Mutating endpoints |
| lockout.minutes | 15 | After repeated failed logins |
| lockout.failures | 5 | Consecutive failures before lockout |

## cache
| Key | Default | Meaning |
|---|---|---|
| ttl_config_sec | 10 | Config cache |
| ttl_calendar_sec | 3600 | Calendar |
| ttl_metrics_sec | 300 | Latest screener metrics |

## auth
| Key | Default | Meaning |
|---|---|---|
| session_idle_min / absolute_hours | 30 / 12 | Session limits |
| totp_enabled | false | Recommended before live |
| viewer_enabled | false | Read-only second role |
| password_hash | argon2id | (env `ADMIN_PASSWORD` / `VIEWER_PASSWORD`) |
| cookie_secure | false | Set true behind HTTPS |
| cors_origins | [http://localhost:5173] | Allowed browser origins |

## logging
| Key | Default | Meaning |
|---|---|---|
| secret_patterns | password, secret, token, api_key, authorization | Key fragments redacted before logs and audit |

## ui
| Key | Type | Default | Meaning |
|---|---|---|---|
| palette_search_debounce_ms | int | 200 | Wait after the last command-palette keystroke before GET /search |
| motion_fast_ms | int | 150 | Hover, press, and colour transitions |
| motion_base_ms | int | 220 | Tabs, menus, toasts, skeleton handoff |
| motion_slow_ms | int | 340 | Number odometer and theme wipe |
| hold_confirm_ms | int | 900 | Hold duration for kill-switch release, live enable, and config rollback |
| recent_etf_limit | int | 6 | Recently viewed ETF count kept in the browser |

## worker
| Key | Default | Meaning |
|---|---|---|
| leader_lock_key | 1001 | Postgres advisory lock id for the single job leader |
