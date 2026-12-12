# Data Model: ML Model Lab

Schema: `ml` for every table below (ADR-007). May reference `etf`, `sip`, `app`.

## model_registry
id; key (e.g., `hgb`, `jev`); kind enum(baseline, sklearn, boosting, ensemble, external); mode enum(off, shadow, gating); params jsonb; pinned_version text null; created_at; mode_changed_at.

## dataset_versions
id; feature_set_version; label_spec jsonb(horizon, threshold); date_from; date_to; etf_ids; row_count; hash.

## model_runs
id; model_id; dataset_id; kind enum(train, walk_forward); seed; started_at; finished_at; status; artifact_path; artifact_hash; params jsonb; fold_metrics jsonb; pooled_metrics jsonb.

## predictions
id; model_id; run_id null; etf_id; decision_id null; as_of date; horizon_days; p_up numeric; label enum(up, flat, down, abstain); confidence numeric; features jsonb; meta jsonb (jev request_id, served model version, latency); created_at. UNIQUE(model_id, etf_id, as_of, horizon_days).

## prediction_outcomes
prediction_id PK; resolved_on date; buy_price_paise; end_price_paise; forward_return; actual_up bool; correct bool null (null when abstain). Prices are integer paise. `forward_return` is a ratio.

## model_metrics
id; model_id; scope enum(walk_forward, live_30d, live_90d, live_all); computed_on date; n; accuracy; balanced_accuracy; precision; recall; f1; roc_auc; pr_auc; brier; log_loss; confusion jsonb; calibration jsonb; decision_value numeric; decision_value_ci jsonb.

## promotion_records
id; model_id; from_mode; to_mode; reason; evidence jsonb; actor (user|auto); created_at.

## jev_usage
date; calls; failures; input_tokens; cost_estimate.

Relationships: runs/predictions/metrics -> model_registry; predictions -> outcomes (1-1); predictions may link to 003 decisions.
