# Data Model: ETF Universe and Screener

Schema: `etf` for every table below (ADR-007). `metric_registry` is code-seeded, not a table. The `etf_metrics_latest` materialized view is also in `etf`.

## etfs
id PK; symbol (unique); isin; name; amc; category text (NSE `ETF Underlying`, stored as published); underlying_index_id FK; listing_date; status enum(active, suspended, delisted); category_override bool; created_at.

## etf_daily_bars
etf_id FK; date; open, high, low, close, adj_close (numeric); volume bigint; traded_value numeric; source; PK(etf_id, date).

## etf_inav
etf_id; date; ts time null; inav numeric; nav_eod numeric null; source; PK(etf_id, date, ts).

## etf_fundamentals
etf_id; as_of date; aum_inr numeric; expense_ratio_pct numeric; source; PK(etf_id, as_of).

## indices
id; name; provider; has_tri bool.
## index_daily
index_id; date; close; tri_close null; PK(index_id, date).

## etf_metric_snapshots
etf_id; as_of date; metrics jsonb (key -> {value, unit, reason null}); PK(etf_id, as_of). Materialised view `etf_metrics_latest` with typed columns for indexed filtering (return_1m, return_1y, cagr_5y, vol, beta, alpha, sharpe, sortino, max_dd, tracking_error, tracking_diff_1y, premium_pct, avg_traded_value_3m, aum_inr, expense_ratio_pct, dist_sma_*, week52_pos, dip_freq_60d).

## metric_registry (code/config seeded)
key; label; unit; type; filterable; sortable; direction_good (higher/lower); description.

## saved_screens
id; name; filters jsonb; sort jsonb; is_preset bool; created_at.

## ingest_runs
id; source; trading_date; status; rows; error; started_at; finished_at.

## basket_draft
symbol PK, references etfs.symbol; target_weight numeric default 0; added_at. Written by add-to-basket. The SIP plan (spec 003) reads it.

Relationships: bars/inav/fundamentals/metrics -> etfs; etfs -> indices.
