# Requirements Quality Checklist: SIP Dip Engine

- [x] Algorithm defined stepwise and deterministic; worked examples E1-E5
- [x] Invariants stated (cash, monthly budget cap) and testable
- [x] Idempotency and replay specified
- [x] Failure paths (stale quotes, unfilled, premium, suspended) specified
- [x] Config keys referenced, no magic numbers
- [x] Paper-to-live path uses same port
- [ ] Owner to confirm default dip scope (per_etf vs basket_avg) after backtest comparison in 005
- [ ] Owner to confirm month-end force-deploy default (2 days)
- [ ] Owner to confirm whether the first month starts mid-month (pro-rated budget)
