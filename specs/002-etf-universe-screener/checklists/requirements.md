# Requirements Quality Checklist: ETF Screener

- [x] Every metric has a formula in research.md
- [x] Data sources and fallbacks defined
- [x] Stale/missing data behaviour specified (n/a with reason, banner)
- [x] Measurable success criteria
- [x] Verify niftyindices TRI download terms/rate limits before implementation. Clause 12 forbids automated collection without written consent, and no rate limit is published. The parser reads a saved file.
- [ ] Decide dip-frequency intraday source (needs intraday snapshots from free provider). Phase 2 uses the written close-below-previous-close approximation.
- [ ] Confirm exact smallcap/midcap ETF candidates once universe is ingested
