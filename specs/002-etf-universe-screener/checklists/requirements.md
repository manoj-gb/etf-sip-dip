# Requirements Quality Checklist: ETF Screener

- [x] Every metric has a formula in research.md
- [x] Data sources and fallbacks defined
- [x] Stale/missing data behaviour specified (n/a with reason, banner)
- [x] Measurable success criteria
- [x] Verify niftyindices TRI download terms/rate limits before implementation. Clause 12 forbids automated collection without written consent, and no rate limit is published. The parser reads a saved file.
- [x] Dip frequency source is `screener.dip_frequency_method`. Default `close_vs_prev_close`. `intraday_vs_prev_close` stays empty until a 15:00 series is stored
- [x] Smallcap and midcap candidates are ingested ETFs whose Underlying Key contains `screener.cap_benchmark_terms` (Smallcap, Midcap). No fixed symbol list
