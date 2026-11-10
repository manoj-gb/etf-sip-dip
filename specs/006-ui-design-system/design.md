# UI Design: Tokens, Components, Pages

Visual direction taken from the trade agent UI (look only, not code): dark TradingView-style console. Source tokens: `tradingViewTheme.ts`, `tailwind.config.js`.

## 1. Design tokens

### Colour
| Token | Value | Use |
|---|---|---|
| `bg.app` | `#050508` | Page background |
| `bg.panel` | `#000000` | Panels/cards |
| `bg.raised` | `#0d0e14` | Hover, inputs, popovers |
| `border.default` | `#363a45` | Panel borders, dividers |
| `border.strong` | `#ffffff` @ 20% | Focus-adjacent emphasis |
| `text.primary` | `#e4e4e7` | Body |
| `text.heading` | `#fafafa` | Headings, key numbers |
| `text.muted` | `#787b86` | Labels, axes |
| `up` | `#089981` | Gain, buy, success |
| `down` | `#f23645` | Loss, error, skipped-down |
| `accent` | `#2962ff` (hover `#448aff`) | Links, primary buttons, selection |
| `brand` | `#10b981` | Brand/positive accents |
| `warn` | `#f59e0b` | Warnings, shadow-mode badge |
| `info` | `#38bdf8` | Neutral info |
Chart: candles up/down use `up`/`down`; SMA lines `#2962ff`, `#f59e0b`, `#a78bfa`; grid `#1c1f2a`.
Contrast: text.primary on bg.panel >= 12:1; muted text >= 4.5:1 (verify `#787b86` on `#000` = 5.2:1, OK). Colour is never the only signal: gain/loss also use +/- sign and arrows.

### Type and spacing
- Fonts: DM Sans (UI), Syne (display headings, sparing), JetBrains Mono / tabular-nums for all numbers.
- Scale (px): 11 label, 12 table, 13 body, 14 control, 16 section, 20 page title, 28 hero metric.
- Spacing 4-pt grid (4,8,12,16,24,32). Radius 4 (controls), 8 (panels). No shadows except popovers; separation by borders.
- Density: compact tables (row 32px) default; comfortable toggle (40px).

### Layout
- App shell: fixed left icon rail (56px, expands to 220px) + top bar (48px: global search, mode badge PAPER/LIVE, kill switch, clock IST with market status) + content max-width 1600px. Mobile: rail becomes bottom sheet drawer.
- Breakpoints: 640, 1024, 1440. Grid: 12 columns, 16px gutters.
- Top bar shows market status chip (Open / Pre-close window / Closed) driven by schedule config.

## 2. Component inventory
- Primitives: Button (primary/secondary/ghost/danger), IconButton, Input, NumberInput (INR formatting), Select, MultiSelect, Slider, Toggle, Tabs, SegmentedControl (timeframes), Badge (status/mode), Tooltip, Modal, Drawer, Toast, Skeleton, EmptyState, ErrorState.
- Data display: StatCard (value, delta, sparkline), DataTable (sortable, sticky header, column picker, virtualised, CSV export), FilterBar (chips + range sliders), KeyValueList, Timeline (events), Diff viewer, CodeBlock (JSON/YAML).
- Charts: PriceChart (lightweight-charts: candles/line, SMA overlays, buy/skip markers), Sparkline, EquityCurve, Heatmap calendar, BarMetric (Recharts), ConfusionMatrix, CalibrationCurve, Gauge (margin utilisation).
- Domain: EtfCard, AllocationBar (target vs actual), DecisionCard (verdict + reasons), CarryMeter, ModelBadge (shadow/gating), ConfigField (schema-driven form row with default/override indicator), VersionHistory, ChecklistItem.
- Behaviour: every async view implements loading (skeleton), empty (explanatory + action), error (retry + correlation id) states.

## 3. Accessibility and interaction
- WCAG 2.1 AA; full keyboard operation (table nav, command palette `Ctrl+K`), visible focus ring `accent`, ARIA for charts via data-table fallback ("View as table"), reduced-motion respected.
- Destructive/live actions (live mode, kill-switch release, rollback) require confirmation; live-mode requires typed text.
- Numbers: INR with Indian grouping (12,34,567), compact lakh/crore on cards (Rs 3.2 L, Rs 1.4 Cr). Timestamps in IST.

## 4. Navigation map
```mermaid
flowchart LR
  Overview --> Screener --> EtfDetail
  Overview --> SipPlan --> DecisionJournal
  Overview --> Ledger
  Overview --> ModelLab
  Overview --> Backtests --> GoalProjection
  Overview --> StrategyLab
  Overview --> Settings
  EtfDetail -->|add to basket| SipPlan
  DecisionJournal -->|replay| DecisionJournal
```
Rail order: Overview, Screener, SIP Plan, Journal, Ledger, Model Lab, Backtests, Strategy Lab (lock icon until unlocked), Settings.

## 5. Page wireframes

### 5.1 Overview
```
+----------------------------------------------------------------------------------+
| ETF ticker: NIFTYBEES 275.58 -0.3%  MID150BEES 238.9 +0.5%  SMALL250 ...  | PAPER |
+----------------------------------------------------------------------------------+
| [Portfolio value] [Invested] [XIRR] [This month carry] [Next window 15:00 in 2h] |
+---------------------------------------------+------------------------------------+
| Portfolio equity curve (vs invested)        | Today's decision                   |
|  [1M 3M 1Y All]                             |  Status: PENDING / BUY / SKIP      |
|                                             |  Reasons list; Carry Rs 6,000      |
+---------------------------------------------+------------------------------------+
| Allocation: target vs actual bars           | Month calendar heatmap (buy/skip)  |
+---------------------------------------------+------------------------------------+
| Recent events (orders, fills, config, model promotions)                          |
+----------------------------------------------------------------------------------+
```
States: no plan yet -> empty state "Create your SIP plan"; data stale -> banner.

### 5.2 Screener
```
+------------------------------------------------------------------+
| Presets: [Low cost index][Liquid smallcap][Low tracking error]    |
| Category chips | Search                                [Save][CSV] |
+--------------+---------------------------------------------------+
| Filters      | Name  Cat  AUM  ER%  TE%  Prem%  1M  1Y 5Y  Vol   |
| AUM  slider  | ... sortable rows, sparkline column, check boxes  |
| ER   slider  |                                                   |
| TE, Premium  | [Compare (up to 4)] [Add to SIP basket]           |
| Liquidity    |                                                   |
| Returns, Risk|                                                   |
| SMA position |                                                   |
+--------------+---------------------------------------------------+
```
States: loading skeleton rows; zero results -> "Relax filters" with active-filter chips; stale metrics banner with last refresh time.

### 5.3 ETF detail
```
Header: name, symbol, category, price, day change, iNAV premium, [Add to basket]
+--------------------------------------+---------------------------------+
| PriceChart (candles, SMA 10/50/200)  | Key metrics: AUM, ER, TE, TD,   |
| timeframes 1D 1W 1M 1Y 5Y            | Sharpe, MaxDD, beta, 52w range  |
+--------------------------------------+---------------------------------+
| Tracking error vs index chart | Index description, top holdings, AMC    |
| Tabs: Returns | Risk | Liquidity | Dip history (how often down day)    |
```

### 5.4 SIP Plan
```
+-----------------------------------------------------------------------+
| Budget Rs [30,000]/mo   Trading days this month: 20   Daily quota 1,500 |
+-----------------------------------+-----------------------------------+
| Basket: ETF rows w/ weight sliders| Dip rules (editable cards):       |
|  [Smallcap 40%][Smallcap2 30%]... | reference, min drop, premium cap, |
|  total must = 100%                | graded tiers, force-deploy days   |
+-----------------------------------+-----------------------------------+
| Month calendar heatmap: buy (green) / skip (grey) / holiday / forced    |
| Carry timeline chart (carry vs deployed)                                |
| Simulation preview: "last 12 months with these rules" [Run backtest]    |
+-----------------------------------------------------------------------+
```
Unsaved-changes bar with diff preview and Save/Discard.

### 5.5 Decision Journal
```
+-------------------------+-------------------------------------------------+
| Day list (filter, date) | Decision 2026-11-12  [BUY] config v14 [Replay]  |
|  12 Nov  BUY  Rs 6,000  | Inputs: quotes table (ref, ltp, drop%, iNAV)     |
|  11 Nov  SKIP up day    | Rules evaluated: each rule pass/fail w/ reason   |
|  10 Nov  SKIP up day    | Model votes (shadow/gating): prob, vote          |
|                         | Allocation: ETF, weight, units, limit price      |
|                         | Orders & fills timeline; charges                 |
|                         | Replay result: MATCH / MISMATCH                  |
+-------------------------+-------------------------------------------------+
```

### 5.6 Orders and Ledger
Tabs: Orders | Fills | Holdings | Lots (FIFO, tax) | Cash ledger | Charges. Each a DataTable with date range, ETF filter, CSV export; Holdings tab shows units, avg cost, LTP, P&L, XIRR; footer totals.

### 5.7 Model Lab
```
+----------------------------------------------------------------------+
| Leaderboard: model | mode | acc | prec | recall | F1 | AUC | Brier | n  |
|   baseline_always, baseline_dip, logreg, hgb, xgb, lgbm, ensemble, jev |
|   [Promote] [Demote] (eligibility explained)                          |
+----------------------------------+-----------------------------------+
| Rolling metric chart (30/90d)    | Confusion matrix (selected model) |
| Calibration curve                | Predictions table + outcomes      |
| Walk-forward folds table         | Train runs (data window, params)  |
+----------------------------------+-----------------------------------+
```

### 5.8 Backtests and Goal Projection
Backtests: config panel (ETFs, dates, rules, broker costs) -> results: equity curves (dip-SIP vs daily SIP vs monthly lump), table of XIRR / MaxDD / avg cost / idle cash / charges, buy-day heatmap. Goal Projection: monthly amount, years, CAGR sliders -> corpus chart with scenarios (12%, 18%, 25%, 40%), required-CAGR for target corpus.

### 5.9 Strategy Lab (locked until holdings threshold)
```
Locked state: progress bar "Rs 1.4 L of Rs 3 L", checklist of prerequisites.
Unlocked: tabs Catalogue | Builder | Backtest scorecard | Deployed | Portfolio | Execution log
Builder: guided blocks [Instrument][Entry][Legs][Exits][Risk] + Advanced drawer
Scorecard: win rate, avg win/loss, expectancy, profit factor, MaxDD, risk of ruin, vs previous run
```

### 5.10 Settings
```
Left: groups (Market, SIP, Basket, Schedule, Dip rules, Execution, ML, Broker/Data, Risk, Notifications, Strategy Lab)
Main: ConfigField rows (label, input, default, override dot, help)
Footer bar: [Preview diff] [Save] [Discard]
Tabs: Editor | Version history (rollback) | Import/Export | Broker cost compare | Live checklist | Audit log
Live checklist: static IP registered, token refresh ok, N paper days, kill switch tested -> [Enable live] typed confirm
```
Schedule group uses time pickers plus a 24h timeline preview showing windows and cutoffs; invalid ordering highlights in `down`.

## 6. Global states
| State | Treatment |
|---|---|
| Loading | Skeletons matching layout, no spinners over data |
| Empty | Icon, one-line reason, primary action |
| Error | Message, retry, correlation id (links to audit) |
| Offline/stale data | Top banner with last-updated time |
| Kill switch on | Persistent red top-bar badge; order actions disabled |
| Live mode | Persistent amber LIVE badge; border accent on top bar |
