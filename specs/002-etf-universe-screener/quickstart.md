# Quickstart: ETF Screener (target)

1. Start stack (spec 001 quickstart).
2. `POST /api/v1/etfs/refresh` and wait for `ingest_runs` to show success.
3. `POST /api/v1/etfs` with `{"categories":["EQUITY"],"search":"Smallcap","filters":[{"metric":"expense_ratio_pct","max":0.3}],"sort":{"metric":"avg_traded_value_3m","dir":"desc"}}`. `EQUITY` is the NSE `ETF Underlying` value. `Smallcap` matches the NSE `Underlying Key`.
4. Open Screener page; apply preset "Liquid smallcap"; select 3 ETFs; "Add to SIP basket".
5. Check any metric tooltip shows as-of date and source.
6. `pytest backend/tests/unit/etf` runs golden metric tests.
