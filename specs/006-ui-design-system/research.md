# Research: UI Design System

## Inputs
- Trade agent UI survey: React 18 + Vite + TS + Tailwind; dark only; TradingView-like panels (`#000` panels, `#363a45` borders, `#089981`/`#f23645`); fonts DM Sans/Syne; lightweight-charts + Recharts. Reused: palette, fonts, patterns (dense rows, timeframe pills). Not reused: dual aesthetic (glass/mesh vs TV), legacy CSS utilities, in-page ad-hoc styling.
- Tickertape screener: filter sidebar + sortable wide table, saved/prebuilt screens, compare.
- Algorooms UX case study: guided block builder with advanced layer, backtest scorecard with benchmark comparison, simulator gate before live, execution log explaining triggers.

## Decisions
| Topic | Decision | Alternatives |
|---|---|---|
| Primitives | Radix UI + Tailwind | MUI/AntD (heavy, hard to match TV look) |
| Charts | lightweight-charts for price, Recharts for metrics | ECharts (bigger) |
| Forms | react-hook-form + zod from JSON Schema | hand-built forms |
| Tables | TanStack Table + Virtual | AG Grid (license/size) |
| Theme | Dark default plus light, Dark/Light/System toggle, semantic tokens with two values each (changed from dark only at owner request) | dark only |
| Fonts | Syne for display headings only (page title, hero metric); DM Sans UI; JetBrains Mono for numbers | Syne everywhere |
| Migration | Strangler: React app in `frontend/app/` at `/app/`, legacy pages ported later | big-bang rewrite |
