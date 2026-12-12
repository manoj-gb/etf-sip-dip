# Data Model: Pledge and Margin

Schema: `margin` for every table and view below (ADR-007). May reference `etf`, `sip`, `app`.

## haircuts
etf_id; as_of; haircut_pct; eligible bool; source; PK(etf_id, as_of).

## pledge_requests
id; etf_id; qty; action enum(pledge, unpledge); status enum(created, awaiting_auth, pending, done, rejected, failed); fee_paise; broker_ref; raw_request jsonb; raw_response jsonb; created_at; updated_at.

## margin_snapshots
id; ts; cash_paise; collateral_value_paise; usable_collateral_paise; margin_used_paise; utilisation_pct; cash_shortfall_paise; interest_projection_paise_per_day; source.

## utilisation_alerts
id; ts; level enum(warn, hard); utilisation_pct; acknowledged bool.

## pledged_positions (view)
etf_id; pledged_qty; free_qty; collateral_value_paise.
