# Implementation Plan: ETF Universe and Screener

**Branch**: `002-etf-universe-screener` | **Spec**: [spec.md](spec.md)

## Summary
Ingestion adapters (NSE, AMFI, niftyindices, broker/free providers) feed price/index tables; a metrics job computes snapshots; a query service exposes filterable screener API; UI per design.md 5.2 and 5.3.

## Technical Context
**Language**: Python 3.12 | **Dependencies**: pandas, numpy, scipy (stats), httpx, tenacity, SQLAlchemy | **Storage**: PostgreSQL (price bars partitioned by year if > 5M rows; unlikely) | **Testing**: pytest with golden-file metric fixtures | **Constraints**: respect provider rate limits; idempotent daily ingest | **Scale**: ~250 ETFs x 10y daily

## Constitution Check
III: refresh times, benchmark, risk-free rate configurable. IV: metric formulas test-first with fixtures. V: metrics use data up to `as_of` only. PASS.

## Project Structure
```text
backend/app/
  domain/etf/ metrics.py, categories.py, models.py
  application/etf/ refresh_universe.py, ingest_eod.py, compute_metrics.py, screener_query.py
  adapters/etf/ nse_bhavcopy.py, nse_etf_list.py, amfi.py, niftyindices.py, broker_instruments.py
  api/routers/etf.py, screens.py
frontend/src/pages/screener/, pages/etf-detail/
```

## Key Decisions
- Metric formulas centralised in `domain/etf/metrics.py`, pure functions on pandas Series.
- Screener query: SQL over `etf_metric_snapshots` latest-per-ETF materialised view; filters validated against a metric registry (name, type, unit, label) which also feeds the UI.
- Category assignment: rules by index name (e.g., "Nifty Smallcap 250") plus manual override table.
- Ingest order per day: universe -> bhavcopy -> iNAV -> index closes -> metrics.

## Complexity Tracking
None.
