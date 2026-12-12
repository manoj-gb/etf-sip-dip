# Requirements Quality Checklist: SIP Dip Engine

- [x] Algorithm defined stepwise and deterministic; worked examples E1-E5
- [x] Invariants stated (cash, monthly budget cap) and testable
- [x] Idempotency and replay specified
- [x] Failure paths (stale quotes, unfilled, premium, suspended) specified
- [x] Config keys referenced, no magic numbers
- [x] Paper-to-live path uses same port
- [x] Default dip scope is `per_etf` (`dip_rules.scope`). `basket_avg` and `index_proxy` stay selectable
- [x] Month-end force-deploy default is 2 days (`dip_rules.force_deploy_last_n_days`)
- [x] A mid-month start is pro-rated. Daily quota is the budget not yet accrued, divided by the trading days left in the month
