# Requirements Quality Checklist: Backtest and Projection

- [x] Benchmarks, metrics and formulas specified
- [x] Overfitting controls (time split, bootstrap, out-of-sample) specified
- [x] Decision-price proxy limitation and warnings stated
- [x] Projection figures verified (see research.md). Rs 3 crore pre-tax needs 48.15% CAGR, shown as 48.2%
- [x] Parity with live engine required (SC-003)
- [x] Attribution step 1 is configurable. Default is a plain SIP in Nifty 50 (`nifty50`)
- [x] Index proxy may extend pre-listing history only when enabled. Default off. Use is flagged
- [x] v1 shows a simple end-of-horizon equity capital-gains estimate beside the pre-tax corpus (FR-015). Surcharge is excluded
