import type { ColumnDef } from "@tanstack/react-table";
import { ArrowLeft, ArrowRight, CalendarClock, Play } from "lucide-react";
import { useMemo, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import {
  Badge,
  Button,
  CalibrationCurve,
  ConfusionMatrix,
  DataTable,
  EquityCurve,
  FilterBar,
  HeatmapCalendar,
  KeyValueList,
  PriceChart,
  StatCard,
  Tabs,
  TabsContent,
  TabsList,
  TabsTrigger,
  Timeline,
} from "../../design-system";
import { formatInr, formatPaise, formatPercent, formatSignedDelta } from "../../lib/format";
import {
  generateScreenerRows,
  SAMPLE_CALIBRATION_BINS,
  SAMPLE_CANDLES,
  SAMPLE_EQUITY_CURVE,
  SAMPLE_HEATMAP_DAYS,
  SAMPLE_MARKERS,
  SAMPLE_SMAS,
  SAMPLE_TIMELINE_EVENTS,
  type ScreenerEtfRow,
} from "../gallery/fixtures";

const SCREENER_SAMPLE = generateScreenerRows(24);

const SCREENER_COLS: ColumnDef<ScreenerEtfRow, unknown>[] = [
  { accessorKey: "symbol", header: "Symbol" },
  { accessorKey: "category", header: "Category" },
  {
    accessorKey: "ltpPaise",
    header: "LTP",
    cell: ({ getValue }) => formatPaise(getValue<number>()),
  },
  {
    accessorKey: "dayChangePct",
    header: "1D %",
    cell: ({ getValue }) => {
      const d = formatSignedDelta(getValue<number>());
      return (
        <span
          className={
            d.direction === "up"
              ? "text-up"
              : d.direction === "down"
                ? "text-down"
                : "text-text-muted"
          }
        >
          {d.text}
        </span>
      );
    },
  },
  {
    accessorKey: "terPct",
    header: "ER %",
    cell: ({ getValue }) => formatPercent(getValue<number>()),
  },
  {
    accessorKey: "signal",
    header: "Signal",
    cell: ({ getValue }) => {
      const s = getValue<ScreenerEtfRow["signal"]>();
      return <Badge tone={s === "BUY" ? "up" : s === "SKIP" ? "warn" : "neutral"}>{s}</Badge>;
    },
  },
];

export function OverviewPage() {
  return (
    <div className="space-y-6">
      <section
        aria-label="ETF ticker strip"
        tabIndex={0}
        className="flex flex-wrap items-center gap-4 overflow-x-auto rounded-panel border border-border bg-panel px-4 py-2 text-table"
      >
        {[
          { sym: "NIFTYBEES", ltp: "₹268.45", delta: -0.62 },
          { sym: "MID150BEES", ltp: "₹214.90", delta: -0.91 },
          { sym: "JUNIORBEES", ltp: "₹718.20", delta: -1.14 },
          { sym: "GOLDBEES", ltp: "₹62.45", delta: 0.48 },
        ].map((item) => {
          const d = formatSignedDelta(item.delta);
          return (
            <Link
              key={item.sym}
              to={`/screener/${item.sym}`}
              className="inline-flex items-center gap-2 whitespace-nowrap hover:text-accent-text"
            >
              <span className="font-semibold text-text-heading">{item.sym}</span>
              <span className="tabular-nums-mono text-text-primary">{item.ltp}</span>
              <span
                className={`tabular-nums-mono ${d.direction === "up" ? "text-up" : "text-down"}`}
              >
                {d.text}
              </span>
            </Link>
          );
        })}
      </section>

      <header className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="font-display text-page font-bold text-text-heading">Overview</h1>
          <p className="mt-1 text-body text-text-muted">
            Daily dip-aware ETF SIP status, carry-forward cash pool, and recent audit events.
          </p>
        </div>
        <Link to="/sip-plan">
          <Button variant="primary" size="sm">
            Open SIP Plan
            <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
          </Button>
        </Link>
      </header>

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-5">
        <StatCard
          label="Portfolio Value"
          value={formatInr("278100.50")}
          delta="7.21"
          sparkline={[240, 248, 244, 255, 268, 278]}
        />
        <StatCard label="Invested" value={formatInr("240000")} subtitle="Paper ledger basis" />
        <StatCard label="Portfolio XIRR" value="15.84%" delta="2.10" subtitle="vs baseline SIP" />
        <StatCard label="This Month Carry" value={formatInr("4500")} subtitle="3 skipped days" />
        <StatCard label="Next Window" value="15:00 IST" subtitle="Daily dip evaluation" />
      </div>

      <div className="grid grid-cols-1 gap-4 xl:grid-cols-3">
        <div className="xl:col-span-2">
          <EquityCurve
            title="Portfolio Equity Curve"
            subtitle="Dip-SIP paper ledger vs invested capital"
            data={SAMPLE_EQUITY_CURVE}
          />
        </div>
        <section className="flex flex-col justify-between gap-4 rounded-panel border border-border bg-panel p-4">
          <div className="space-y-3">
            <div className="flex items-center justify-between">
              <h2 className="text-section font-semibold text-text-heading">
                Today&apos;s Decision
              </h2>
              <Badge tone="warn">PENDING 15:00 IST</Badge>
            </div>
            <KeyValueList
              items={[
                { label: "Carry Pool", value: formatInr("4500") },
                { label: "Daily Quota", value: formatInr("1500") },
                { label: "Eligible Dip ETFs", value: "NIFTYBEES, JUNIORBEES" },
              ]}
            />
          </div>
          <Link to="/journal" className="text-table font-medium text-accent-text hover:underline">
            Inspect Decision Journal -&gt;
          </Link>
        </section>
      </div>

      <div className="grid grid-cols-1 gap-4 xl:grid-cols-2">
        <HeatmapCalendar title="Month Decision Heatmap" days={SAMPLE_HEATMAP_DAYS} />
        <section className="space-y-3">
          <h2 className="text-section font-semibold text-text-heading">Recent Events</h2>
          <Timeline events={SAMPLE_TIMELINE_EVENTS} />
        </section>
      </div>
    </div>
  );
}

export function ScreenerPage() {
  const navigate = useNavigate();
  const [search, setSearch] = useState("");
  const [category, setCategory] = useState("ALL");

  const rows = useMemo(
    () =>
      SCREENER_SAMPLE.filter((r) => {
        if (category !== "ALL" && r.category !== category) return false;
        if (
          search.trim() &&
          !r.symbol.toLowerCase().includes(search.toLowerCase()) &&
          !r.name.toLowerCase().includes(search.toLowerCase())
        ) {
          return false;
        }
        return true;
      }),
    [category, search],
  );

  return (
    <div className="space-y-5">
      <header>
        <h1 className="font-display text-page font-bold text-text-heading">ETF Screener</h1>
        <p className="mt-1 text-body text-text-muted">
          Filter NSE ETFs by cost, tracking error, liquidity, and dip signals. Select any row (or
          press Enter) to inspect ETF Detail.
        </p>
      </header>

      <FilterBar
        search={search}
        onSearchChange={setSearch}
        searchPlaceholder="Search symbol or ETF name..."
        chips={[
          { id: "ALL", label: "All", active: category === "ALL" },
          { id: "Equity", label: "Equity", active: category === "Equity" },
          { id: "Gold", label: "Gold", active: category === "Gold" },
          { id: "Debt", label: "Debt", active: category === "Debt" },
          { id: "International", label: "International", active: category === "International" },
        ]}
        onToggleChip={setCategory}
        onReset={() => {
          setSearch("");
          setCategory("ALL");
        }}
      />

      <DataTable
        data={rows}
        columns={SCREENER_COLS}
        caption="NSE ETF Screener (Skeleton)"
        exportFilename="screener-skeleton.csv"
        onRowSelect={(row) => navigate(`/screener/${row.symbol}`)}
      />
    </div>
  );
}

export function EtfDetailPage() {
  const { symbol = "NIFTYBEES" } = useParams();
  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="space-y-1">
          <Link
            to="/screener"
            className="inline-flex items-center gap-1 text-label text-accent-text hover:underline"
          >
            <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
            Back to Screener
          </Link>
          <div className="flex items-center gap-2">
            <h1 className="font-display text-page font-bold text-text-heading">{symbol}</h1>
            <Badge tone="up">NSE ETF</Badge>
          </div>
        </div>
        <Link to="/sip-plan">
          <Button variant="primary" size="sm">
            Add to SIP basket
          </Button>
        </Link>
      </div>

      <div className="grid grid-cols-1 gap-4 xl:grid-cols-3">
        <div className="xl:col-span-2">
          <PriceChart
            title={`Sample candles (skeleton) — ${symbol}`}
            candles={SAMPLE_CANDLES}
            smas={SAMPLE_SMAS}
            markers={SAMPLE_MARKERS}
          />
        </div>
        <KeyValueList
          items={[
            { label: "Expense Ratio", value: "0.04%" },
            { label: "Tracking Error", value: "0.03%" },
            { label: "iNAV Premium", value: "+0.06%" },
            { label: "AUM", value: "₹34,210 Cr" },
            { label: "Down-Day Frequency", value: "46.2%" },
          ]}
        />
      </div>
    </div>
  );
}

export function SipPlanPage() {
  return (
    <div className="space-y-6">
      <header className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="font-display text-page font-bold text-text-heading">SIP Plan</h1>
          <p className="mt-1 text-body text-text-muted">
            Monthly budget, ETF basket target weights (must sum to 100%), and dip-carry rules.
          </p>
        </div>
        <Link to="/backtests">
          <Button variant="secondary" size="sm">
            <Play className="h-3.5 w-3.5" aria-hidden="true" />
            Run 12m Backtest
          </Button>
        </Link>
      </header>

      <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
        <StatCard
          label="Monthly Budget"
          value={formatInr("30000")}
          subtitle="Configurable in sip.*"
        />
        <StatCard label="Trading Days" value="20" subtitle="From trading_calendar" />
        <StatCard
          label="Daily Quota"
          value={formatInr("1500")}
          subtitle="Carries forward on skips"
        />
      </div>

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        <section className="space-y-3 rounded-panel border border-border bg-panel p-4">
          <div className="flex items-center justify-between">
            <h2 className="text-section font-semibold text-text-heading">Target Basket</h2>
            <Badge tone="up">Total: 100%</Badge>
          </div>
          <KeyValueList
            items={[
              { label: "NIFTYBEES", value: "45%" },
              { label: "JUNIORBEES", value: "30%" },
              { label: "MID150BEES", value: "15%" },
              { label: "GOLDBEES", value: "10%" },
            ]}
          />
        </section>

        <section className="space-y-3 rounded-panel border border-border bg-panel p-4">
          <div className="flex items-center gap-2">
            <CalendarClock className="h-4 w-4 text-accent-text" aria-hidden="true" />
            <h2 className="text-section font-semibold text-text-heading">Dip & Carry Rules</h2>
          </div>
          <KeyValueList
            items={[
              { label: "Min drop threshold", value: "0.0% vs prev close" },
              { label: "iNAV premium cap", value: "+0.50%" },
              { label: "Force-deploy last N days", value: "2 trading days" },
              { label: "Decision window", value: "15:00–15:15 IST" },
            ]}
          />
        </section>
      </div>

      <HeatmapCalendar title="Month Execution Schedule" days={SAMPLE_HEATMAP_DAYS} />
    </div>
  );
}

export function JournalPage() {
  return (
    <div className="space-y-6">
      <header>
        <h1 className="font-display text-page font-bold text-text-heading">Decision Journal</h1>
        <p className="mt-1 text-body text-text-muted">
          Deterministic daily verdict, captured quote snapshot, rule evaluations, model votes, and
          replay verification.
        </p>
      </header>

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
        <section className="space-y-2 rounded-panel border border-border bg-panel p-4">
          <h2 className="text-section font-semibold text-text-heading">Recent Sessions</h2>
          <KeyValueList
            items={[
              { label: "2026-12-11", value: "BUY · ₹3,000", tone: "up" },
              { label: "2026-12-10", value: "SKIP · +0.61%", tone: "warn" },
              { label: "2026-12-09", value: "BUY · ₹1,500", tone: "up" },
            ]}
          />
        </section>

        <section className="space-y-4 rounded-panel border border-border bg-panel p-4 lg:col-span-2">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-border pb-3">
            <div className="flex items-center gap-2">
              <h2 className="text-section font-semibold text-text-heading">Decision 2026-12-11</h2>
              <Badge tone="up">BUY</Badge>
              <Badge tone="neutral">config v14</Badge>
            </div>
            <Badge tone="up">REPLAY: MATCH</Badge>
          </div>
          <Timeline events={SAMPLE_TIMELINE_EVENTS} />
        </section>
      </div>
    </div>
  );
}

export function LedgerPage() {
  const columns: ColumnDef<{
    id: string;
    symbol: string;
    qty: number;
    value: string;
    status: string;
  }>[] = [
    { accessorKey: "id", header: "Order ID" },
    { accessorKey: "symbol", header: "Symbol" },
    { accessorKey: "qty", header: "Units" },
    { accessorKey: "value", header: "Value" },
    { accessorKey: "status", header: "Status" },
  ];
  const sampleOrders = [
    {
      id: "ORD-20261211-01",
      symbol: "NIFTYBEES",
      qty: 7,
      value: formatInr("1879.15"),
      status: "FILLED",
    },
    {
      id: "ORD-20261211-02",
      symbol: "JUNIORBEES",
      qty: 2,
      value: formatInr("1436.40"),
      status: "FILLED",
    },
  ];

  return (
    <div className="space-y-6">
      <header>
        <h1 className="font-display text-page font-bold text-text-heading">Orders & Ledger</h1>
        <p className="mt-1 text-body text-text-muted">
          Audited paper ledger covering orders, fills, FIFO lots, cash ledger, and statutory
          charges.
        </p>
      </header>

      <Tabs defaultValue="orders">
        <TabsList>
          <TabsTrigger value="orders">Orders</TabsTrigger>
          <TabsTrigger value="fills">Fills</TabsTrigger>
          <TabsTrigger value="holdings">Holdings</TabsTrigger>
          <TabsTrigger value="lots">Lots (FIFO)</TabsTrigger>
          <TabsTrigger value="cash">Cash ledger</TabsTrigger>
          <TabsTrigger value="charges">Charges</TabsTrigger>
        </TabsList>
        <TabsContent value="orders">
          <DataTable data={sampleOrders} columns={columns} exportFilename="paper-orders.csv" />
        </TabsContent>
        {(["fills", "holdings", "lots", "cash", "charges"] as const).map((tab) => (
          <TabsContent key={tab} value={tab}>
            <DataTable
              data={[]}
              columns={columns}
              emptyTitle={`No ${tab} loaded yet`}
              emptyDescription="Connects to feature 003 paper-ledger endpoints in the page-port pass."
            />
          </TabsContent>
        ))}
      </Tabs>
    </div>
  );
}

export function ModelLabPage() {
  interface ModelRow {
    model: string;
    mode: "SHADOW" | "BASELINE";
    accuracy: string;
    f1: string;
    brier: string;
    samples: number;
  }
  const modelCols: ColumnDef<ModelRow, unknown>[] = [
    { accessorKey: "model", header: "Model" },
    {
      accessorKey: "mode",
      header: "Mode",
      cell: ({ getValue }) => {
        const m = getValue<ModelRow["mode"]>();
        return <Badge tone={m === "SHADOW" ? "warn" : "neutral"}>{m}</Badge>;
      },
    },
    { accessorKey: "accuracy", header: "Acc" },
    { accessorKey: "f1", header: "F1" },
    { accessorKey: "brier", header: "Brier" },
    { accessorKey: "samples", header: "n" },
  ];
  const models: ModelRow[] = [
    {
      model: "baseline_always",
      mode: "BASELINE",
      accuracy: "51.2%",
      f1: "0.52",
      brier: "0.249",
      samples: 275,
    },
    {
      model: "baseline_dip",
      mode: "BASELINE",
      accuracy: "58.4%",
      f1: "0.59",
      brier: "0.231",
      samples: 275,
    },
    {
      model: "logreg",
      mode: "SHADOW",
      accuracy: "61.1%",
      f1: "0.62",
      brier: "0.218",
      samples: 275,
    },
    { model: "hgb", mode: "SHADOW", accuracy: "63.6%", f1: "0.64", brier: "0.209", samples: 275 },
    { model: "xgb", mode: "SHADOW", accuracy: "64.0%", f1: "0.65", brier: "0.205", samples: 275 },
    { model: "lgbm", mode: "SHADOW", accuracy: "63.2%", f1: "0.64", brier: "0.208", samples: 275 },
    {
      model: "ensemble",
      mode: "SHADOW",
      accuracy: "65.5%",
      f1: "0.66",
      brier: "0.198",
      samples: 275,
    },
    { model: "jev", mode: "SHADOW", accuracy: "64.7%", f1: "0.65", brier: "0.201", samples: 275 },
  ];

  return (
    <div className="space-y-6">
      <header className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="font-display text-page font-bold text-text-heading">Model Lab</h1>
          <p className="mt-1 text-body text-text-muted">
            Walk-forward leaderboard comparing statistical models and Jev in shadow mode before
            gating eligibility.
          </p>
        </div>
        <Badge tone="warn">All candidate models start in SHADOW</Badge>
      </header>

      <DataTable
        data={models}
        columns={modelCols}
        caption="Leaderboard"
        exportFilename="model-lab.csv"
      />

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        <ConfusionMatrix
          title="Selected Model Confusion Matrix (ensemble)"
          tp={94}
          fp={18}
          fn={21}
          tn={142}
        />
        <CalibrationCurve title="Probability Calibration" bins={SAMPLE_CALIBRATION_BINS} />
      </div>
    </div>
  );
}

export function BacktestsPage() {
  return (
    <div className="space-y-6">
      <header>
        <h1 className="font-display text-page font-bold text-text-heading">
          Backtests & Goal Projection
        </h1>
        <p className="mt-1 text-body text-text-muted">
          Historical dip-SIP simulations with full Indian statutory charges and long-horizon corpus
          projections.
        </p>
      </header>

      <Tabs defaultValue="backtest">
        <TabsList>
          <TabsTrigger value="backtest">Dip-SIP Backtest</TabsTrigger>
          <TabsTrigger value="goal">Goal Projection</TabsTrigger>
        </TabsList>
        <TabsContent value="backtest">
          <div className="space-y-4">
            <div className="grid grid-cols-1 gap-4 md:grid-cols-4">
              <StatCard label="Dip-SIP XIRR" value="16.42%" delta="1.85" />
              <StatCard label="Baseline Daily XIRR" value="14.57%" />
              <StatCard label="Max Drawdown" value="-9.80%" delta="-0.60" />
              <StatCard label="Total Statutory Charges" value={formatInr("1428.50")} />
            </div>
            <EquityCurve
              title="Dip-SIP vs Daily Baseline"
              subtitle="Net of brokerage, STT, stamp, exchange, SEBI, and GST"
              data={SAMPLE_EQUITY_CURVE}
            />
          </div>
        </TabsContent>
        <TabsContent value="goal">
          <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
            <StatCard
              label="Monthly Contribution"
              value={formatInr("30000")}
              subtitle="10 years horizon"
            />
            <StatCard label="12% CAGR Scenario" value="₹69.7 L" />
            <StatCard label="18% CAGR Scenario" value="₹1.01 Cr" />
          </div>
        </TabsContent>
      </Tabs>
    </div>
  );
}
