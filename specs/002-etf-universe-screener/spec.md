# Feature Specification: ETF Universe and Screener

**Feature Branch**: `002-etf-universe-screener` | **Created**: 2026-11-10 | **Status**: Draft

**Input**: Tickertape-style screener for NSE-listed ETFs (India-first) with category browsing, rich metrics, saved screens, compare and add-to-basket.

## User Scenarios & Testing

### User Story 1 - Find ETFs by filters (P1)
Investor filters by category, AUM, expense ratio, tracking error, liquidity, returns and risk, and sorts results.
**Independent Test**: Seed ETFs from the NSE list; filter `category=EQUITY` and search the exchange Underlying Key (for example `Smallcap`) with `expense_ratio<0.3` and `avg_traded_value_3m>1cr`; result equals that set.
**Acceptance**: 1. **Given** filters, **When** applied, **Then** only matching ETFs are shown with count. 2. **Given** a sort column, **Then** order is correct and stable. 3. **Given** no matches, **Then** an empty state lists active filters.

### User Story 2 - Inspect an ETF (P1)
ETF detail shows price chart, metrics, tracking error vs index, premium/discount history, and dip history (share of days down at 15:00).
**Acceptance**: 1. **Given** an ETF, **Then** every metric displays its as-of date and source. 2. **Given** missing data (new ETF), **Then** metric shows "n/a" with reason, not zero.

### User Story 3 - Pick and compare for the SIP basket (P1)
Compare up to 4 ETFs side by side; "Add to basket" sends selection to SIP Plan.
**Acceptance**: 1. **Given** 5 selected, **Then** the 5th is refused with a message. 2. **Given** add-to-basket, **Then** SIP Plan basket draft includes ETF with default weight 0 awaiting user input.

### User Story 4 - Saved and preset screens (P2)
Presets: Low-cost index (NSE category EQUITY, low expense), Liquid smallcap (NSE category EQUITY plus the exchange underlying name), Low tracking error. User can save/rename/delete screens.

### User Story 5 - Data stays fresh and traceable (P2)
Daily jobs ingest ETF list, prices, iNAV, expense ratio, index history; metrics recomputed; failures are visible.
**Acceptance**: 1. **Given** a provider failure, **Then** previous metrics remain with a stale banner and an alert. 2. **Given** a new ETF listed, **Then** it appears after the next universe refresh.

### Edge Cases
- ETF delisted or suspended: flagged `inactive`, hidden by default, still available for historical holdings.
- Corporate actions/splits: price series adjusted; flagged in notes.
- Thinly traded ETF: liquidity warning chip when avg traded value below configurable floor.
- Index data missing: tracking error shown as n/a.

## Requirements
- **FR-001**: Maintain the ETF universe from the NSE ETF list and the broker instrument master. `category` is the NSE column `ETF Underlying` as published (`EQUITY`, `DEBT`, `COMMODITY`, `GLOBAL INDICES`). The benchmark is the NSE column `Underlying Key` (for example `Nifty Smallcap 250`, `GOLD`). Do not derive a second cap-size or sector taxonomy. A stored `category_override` is kept on the next ingest.
- **FR-002**: Store daily OHLCV, iNAV, AUM, expense ratio, underlying index, AMC.
- **FR-003**: Compute and expose metrics per `data-model.md` (returns 1D..5Y CAGR, volatility, beta, alpha, Sharpe, Sortino, max drawdown, tracking error, tracking difference, premium/discount, liquidity, SMA distances, 52w range, dip frequency).
- **FR-004**: Filter by any metric with ranges and multi-select; sort; paginate; export CSV.
- **FR-005**: Saved screens and presets; compare up to 4.
- **FR-006**: Every metric carries `as_of` and `source`; formulas documented in research.md.
- **FR-007**: Refresh schedule is configurable (`schedule.eod_data`, `schedule.metrics_refresh`).
- **FR-008**: Provide ETF quote history API for charts and for spec 003/004/005 consumers.
- **FR-009**: Benchmark for beta/alpha/Sharpe configurable (default Nifty 50 TRI; risk-free rate configurable, default 6.5%).

### Key Entities
ETF, Daily price bar, iNAV record, Metric snapshot, Index series, Saved screen, Category.

## Success Criteria
- **SC-001**: Filter/sort over the full ETF universe (~250) returns in under 300 ms.
- **SC-002**: Tracking error and returns match an independent reference calculation within 0.05 pp on a 10-ETF test set.
- **SC-003**: 100% of displayed metrics show as-of date and source.
- **SC-004**: Investor can choose a 3-ETF basket via screener in under 3 minutes.

## Assumptions
- NSE bhavcopy, AMFI/AMC factsheets and niftyindices provide free daily data; AUM/expense ratio may update monthly.
- Only Indian-listed ETFs in v1; US ETFs out of scope.
- No premium data vendor required.
