# Data Model: SIP Dip Engine and Paper Ledger

Schema: `sip` for every table, enum and the `holdings` view below, plus `broker_cost_schedules` from 001 (ADR-007). FKs to `etf.etfs` and `app.*` are allowed; the reverse is not.

Money in paise (bigint). Units integer. Timestamps UTC.

## sip_plans
id; name; status(draft, active, paused, ended); monthly_budget_paise; start_date; end_date null; config_version; created_at; pending_budget_paise null; pending_allocations jsonb null; pending_effective date null (applied on the next trading day).
## plan_allocations
plan_id; etf_id; target_weight numeric; min_weight; max_weight; PK(plan_id, etf_id).

## month_states
plan_id; month (yyyy-mm); budget_paise; deployed_paise; trading_days int; PK(plan_id, month).

## carry_buckets
plan_id; etf_id null (null = pool); balance_paise; updated_at.

## daily_decisions
id uuid PK; plan_id; trading_date; verdict enum(BUY, SKIP, FORCED_BUY, BLOCKED, SKIP_DATA, ERROR); reasons jsonb; inputs_snapshot jsonb; per_etf jsonb; carry_before jsonb; carry_after jsonb; model_votes jsonb; config_version; evaluated_at; replay_status enum(unreplayed, match, mismatch); UNIQUE(plan_id, trading_date).

## orders
id uuid; decision_id FK; etf_id; side; qty; order_type; limit_price_paise; product; status enum(created, placed, partial, filled, cancelled, rejected); broker; broker_order_id; client_order_id unique; attempt int; reserved_from_carry_paise; pull_paise; spend_paise; carry_bucket (empty string is the pool); raw_request jsonb; raw_response jsonb; placed_at; closed_at.
## fills
id; order_id; qty; price_paise; ts; broker_trade_id.
## charges
id; fill_id; brokerage_paise; stt_paise; stamp_paise; exchange_paise; sebi_paise; gst_paise; dp_paise; total_paise; schedule_id.
## lots
id; etf_id; fill_id; open_qty; remaining_qty; cost_price_paise; acquired_date; (FIFO order by acquired_date, id).
## holdings (view)
etf_id; symbol; qty; avg_cost_paise; invested_paise. Market value and unrealised P&L are applied when the ledger is read, from the latest bar, so the view does not change on every quote.

## cash_ledger
id; ts; plan_id; type enum(QUOTA_ACCRUAL, DEPLOYMENT, CHARGE, REFUND_UNFILLED, ADJUSTMENT, MONTH_ROLLOVER); etf_id null; amount_paise (signed); balance_after_paise; decision_id null; ref_id.
Invariant (checked by test and nightly job): `sum(QUOTA_ACCRUAL) - sum(DEPLOYMENT net of refunds) - charges = carry total`.

## paper_state
seed; slippage_bps; used for deterministic fills.

Relationships: decision 1-n orders 1-n fills 1-1 charges; fills -> lots.
