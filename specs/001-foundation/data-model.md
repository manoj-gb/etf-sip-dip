# Data Model: Foundation

Schemas: `app` for every table below except `broker_cost_schedules`, which lives in `sip` (ADR-007; moved by migration 0004).

All timestamps `timestamptz` UTC. Money in integer paise (`bigint`) unless noted.

## config_versions
| Column | Type | Notes |
|---|---|---|
| id | bigserial PK | monotonically increasing = version |
| created_at | timestamptz | |
| actor | text | user or `system` |
| snapshot | jsonb | full resolved DB-override layer (no secrets) |
| diff | jsonb | vs previous |
| reason | text null | user note |
| rolled_back_from | bigint null FK | |

## audit_events (append-only; trigger blocks UPDATE/DELETE)
id bigserial PK; ts timestamptz; actor text; event_type text (indexed); entity_type text; entity_id text; correlation_id uuid (indexed); config_version bigint; payload jsonb (redacted).

## job_runs
id bigserial; job_name text; trading_date date; status enum(started, succeeded, failed, skipped); started_at; finished_at; config_version; detail jsonb. UNIQUE(job_name, trading_date) for once-per-day jobs; interval jobs use `trading_date + slot`.

## trading_calendar
date PK; is_trading_day bool; session_open time; session_close time; note text; source enum(nse, override).

## provider_status
provider text PK; kind enum(broker, data); last_ok timestamptz; last_error text; consecutive_failures int.

Added for ADR-006 on `provider_status`: `breaker_state enum(closed, open, half_open)`, `opened_at timestamptz null`, `next_probe_at timestamptz null`, `last_latency_ms int`.

## login_attempts
id; ts; ip; success bool; locked_until timestamptz null.

## broker_cost_schedules
id; broker text; effective_from date; brokerage_delivery_pct numeric; brokerage_delivery_flat_paise int; brokerage_min_paise; stt_buy_pct; stt_sell_pct; stamp_buy_pct; exchange_pct; sebi_per_crore_paise; gst_pct; dp_charge_sell_paise; pledge_fee_paise; notes. Versioned by effective_from.

## encrypted_secrets
name PK; ciphertext bytea; updated_at (e.g., broker access token, with expiry column).

## Relationships
`config_version` columns reference `config_versions.id`; audit and job rows are never deleted.
