# Implementation Plan: SIP Dip Engine and Paper Ledger

**Branch**: `003-sip-dip-engine-paper-ledger` | **Spec**: [spec.md](spec.md)

## Summary
A pure, deterministic `evaluate_day` domain function (carry, dip rules, allocation, sizing) wrapped by application use cases (EvaluateDay, PlaceOrders, Reconcile) running on worker schedules, persisting everything to the ledger; PaperBroker and cost model; UI per design.md 5.4-5.6.

## Technical Context
**Language**: Python 3.12 | **Dependencies**: Decimal, pydantic, SQLAlchemy, scipy.optimize (XIRR) | **Storage**: PostgreSQL | **Testing**: pytest, hypothesis (invariants), golden decision fixtures | **Constraints**: evaluate_day has no I/O or clock | **Scale**: ~3 ETFs x 250 days/year

## Constitution Check
I Paper default via GuardedBroker. II snapshot + replay. III all rules from config. IV worked examples become tests first. V gating never increases risk. VI cost model per fill. PASS.

## Project Structure
```text
backend/app/
  domain/sip/ quota.py, dip_rules.py, allocation.py, sizing.py, evaluate_day.py, carry.py, state.py
  domain/costs/ schedule.py, charges.py
  domain/ledger/ cash.py, lots.py, holdings.py, xirr.py
  application/sip/ evaluate_day_job.py, place_orders.py, reconcile.py, replay.py, plan_service.py
  adapters/broker/ paper.py (fill model), dhan.py (live later)
  api/routers/ plans.py, decisions.py, orders.py, ledger.py
frontend/src/pages/sip-plan/, journal/, ledger/
```

## Algorithm (authoritative; mirrored in tests)
Inputs: `date`, `plan`, `carry` (buckets), `month_state` (budget, deployed_mtd, remaining_trading_days incl. today), `quotes[etf]`, `holdings_value[etf]`, `model_votes`, `config`.
1. **Accrue**: `quota = remaining_budget_for_month / remaining_trading_days` under `equal_per_trading_day` (recomputed daily, so mid-month changes and pull-forward self-correct). Add `quota * weight_i` to bucket_i (per_etf) or to the pool.
2. **Data check**: ETF usable iff quote age <= `require_fresh_quote_sec` and premium <= cap. Else reason code, bucket untouched.
3. **Dip test**: `drop_pct = (ref - ltp)/ref*100` with `ref` from `reference_price`. Scope: `per_etf` tests each ETF; `basket_avg` tests weighted-average drop (usable ETFs); `index_proxy` tests a configured index drop. Qualifies if `drop_pct >= min_drop_pct`.
4. **Tier**: highest tier with `drop >= tier.drop` gives `deploy_fraction` and `pull_forward`.
5. **Forced**: if `remaining_trading_days <= force_deploy_last_n_days`, treat as qualifying with fraction 1 (reason FORCED) unless rollover config says otherwise.
6. **Model gate** (only models in gating mode): per `gate_vote_rule`; may scale deploy_fraction to 0 (BLOCKED_BY_MODEL). Ignored when FORCED.
7. **Amount**: `amount = bucket_or_pool * deploy_fraction (+ pull_forward * unaccrued_remaining_budget)`, capped by `max_deploy_per_day_inr`, month budget headroom, `max_carry` rules.
8. **Allocate** (pool modes): `eff_i = target_i + tilt * max(0, target_i - actual_i)` only if `|target_i - actual_i| > tolerance`; clamp to [min,max]; renormalise; `amount_i = amount * eff_i`. Under `per_etf` each ETF spends its own bucket (tilt not applied).
9. **Size**: `limit_i = ltp * (1 + limit_offset_bps/10000)`; `units_i = floor(amount_i / limit_i)`; if `units_i*limit_i < min_order_value` skip leg. Unspent amount returns to its bucket/pool.
10. **Result**: `DailyDecision{verdict (BUY|SKIP|FORCED_BUY|BLOCKED|SKIP_DATA), reasons[], per_etf{...}, orders[], carry_after}`.

### Worked examples (become test fixtures)
**E1 basket_avg**: budget 40,000, 20 days, weights 40/30/30, min_drop 0, tiers [{0,1.0}]. Days 1-3 up: carry 2,000 / 4,000 / 6,000, SKIP. Day 4 down 0.8%: pool 8,000 -> 3,200 / 2,400 / 2,400. With limits 100 / 80 / 120: units 32 / 30 / 20 = spend 3,200 / 2,400 / 2,400, carry_after 0.
**E2 per_etf**: same quotas; buckets accrue A 800/day, B 600/day, C 600/day. Day 4 only A is down: A's bucket (4 x 800 = 3,200) is deployed; B (2,400) and C (2,400) keep accumulating; carry_after = 4,800 (before whole-unit rounding).
**E3 graded**: day 5, drop 2.3%, tier {2, 1.0, pull 0.5}, remaining days after today 10, remaining unaccrued budget 20,000, pool 2,000: amount = 2,000 + 0.5 x 20,000 = 12,000 (headroom check: deployed_mtd + 12,000 <= budget). Subsequent quota = (remaining_budget) / (remaining days).
**E4 forced**: last 2 days, carry 7,000, no dip, force_deploy_last_n_days=2 -> on day 19 (remaining incl. today = 2) deploys all 7,000+quota, verdict FORCED_BUY.
**E5 premium cap**: ETF B premium 0.8% > 0.5%: B excluded; weights renormalised over A and C; reason `PREMIUM_TOO_HIGH` for B; B's accrual remains in its share of carry.

## Paper fill model
Fill at `quote_price_at_placement * (1 + slippage_bps)` if limit >= that price; else wait until reprice attempts exhausted then cancel at cutoff. Config: `paper.slippage_bps` (default 5), `paper.partial_fill_prob` (default 0). Deterministic given seed (stored).

## Cost model
`charges(side, value, schedule)`: brokerage (pct or flat, min) + STT + stamp (buy) + exchange + SEBI + GST (18% on brokerage+exchange+SEBI) + DP (sell). Stored itemised per fill; rounding to paise per component. Used identically by 005.

## Complexity Tracking
None.
