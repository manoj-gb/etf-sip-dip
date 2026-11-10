# Implementation Plan: Strategy Lab

**Branch**: `008-strategy-lab` | **Spec**: [spec.md](spec.md) | **Status**: design only

## Summary
Versioned strategy definitions, event-driven backtester, risk engine, paper/live executor through `BrokerPort`, validation gate, and a block-builder UI.

## Technical Context
**Language**: Python 3.12 | **Dependencies**: pandas, numpy, numba (optional), pydantic discriminated unions for strategy schema, TA-Lib or `ta`/pandas-ta for indicators | **Storage**: PostgreSQL (+ parquet files for 1-min history) | **Testing**: pytest, hypothesis for risk engine, golden backtests | **Constraints**: latency of risk checks < 50 ms; static IP for live | **Scale**: 1-5 strategies, index options + liquid ETFs/futures

## Constitution Check
I paper-first plus gate. II execution log + audit. III limits configurable. IV risk engine tests first. V no look-ahead in backtester. VI costs and slippage. VII reuse ports; new storage (parquet) justified below. PASS with note.

## Project Structure
```text
backend/app/
  domain/strategy/ schema.py, templates/, indicators.py, signals.py
  domain/risk/ engine.py, limits.py, gate.py
  domain/backtest_intraday/ engine.py, fills.py, metrics.py, monte_carlo.py
  application/strategy/ deploy.py, tick_loop.py, square_off.py, validate.py
  adapters/data/ intraday_history.py (parquet), option_chain.py
  api/routers/strategies.py, deployments.py, risk.py
frontend/src/pages/strategy-lab/ (catalogue, builder, scorecard, deployed, portfolio, exec-log, margin)
```

## Key Decisions
- Strategy JSON schema: `{instrument, lots, entry{time,conditions[]}, legs[], exits{...}, reentry{...}, risk{...}, filters{regime?, blackout?}}`; compiled to an executable plan.
- Risk engine inputs: P&L stream, positions, margin snapshot (007), config; outputs: allow/deny/square-off actions. Pure and tested; executor must call it.
- Tick loop at configurable interval (default 5 s) in worker; uses broker websocket if available else polling with rate limits.
- Gate (`domain/risk/gate.py`): pure function over backtest metrics, OOS metrics, paper metrics and checklist -> allowed/not with reasons.
- Parquet used only for bulk intraday history (Postgres inefficient for 100M rows); justified in Complexity Tracking.

## Complexity Tracking
| Violation | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| Parquet files in addition to Postgres | 1-min option history volume | Postgres would be slow/large for scan-heavy backtests |
