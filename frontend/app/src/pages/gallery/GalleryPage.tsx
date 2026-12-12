import type { ColumnDef } from "@tanstack/react-table";
import { RefreshCw, Settings } from "lucide-react";
import { useMemo, useState } from "react";
import {
  Badge,
  Button,
  CalibrationCurve,
  CodeBlock,
  ConfusionMatrix,
  DataTable,
  DiffViewer,
  Drawer,
  EmptyState,
  EquityCurve,
  ErrorState,
  FilterBar,
  Gauge,
  HeatmapCalendar,
  IconButton,
  Input,
  KeyValueList,
  Modal,
  NumberInput,
  PriceChart,
  SegmentedControl,
  Select,
  Skeleton,
  Sparkline,
  StatCard,
  Tabs,
  TabsContent,
  TabsList,
  TabsTrigger,
  Timeline,
  Toggle,
  Tooltip,
  useToast,
} from "../../design-system";
import { formatInr, formatPaise, formatPercent, formatSignedDelta } from "../../lib/format";
import {
  generateScreenerRows,
  SAMPLE_CALIBRATION_BINS,
  SAMPLE_CANDLES,
  SAMPLE_CONFIG_DIFF,
  SAMPLE_EQUITY_CURVE,
  SAMPLE_HEATMAP_DAYS,
  SAMPLE_MARKERS,
  SAMPLE_SMAS,
  SAMPLE_TIMELINE_EVENTS,
  type ScreenerEtfRow,
} from "./fixtures";

const GALLERY_ROWS_5000 = generateScreenerRows(5000);

type Timeframe = "1M" | "3M" | "6M" | "ALL";
const TIMEFRAME_BARS: Record<Timeframe, number> = {
  "1M": 22,
  "3M": 66,
  "6M": 130,
  ALL: 999,
};

const SCREENER_COLUMNS: ColumnDef<ScreenerEtfRow, unknown>[] = [
  { accessorKey: "symbol", header: "Symbol" },
  { accessorKey: "name", header: "ETF Name" },
  { accessorKey: "category", header: "Category" },
  {
    accessorKey: "ltpPaise",
    header: "LTP",
    meta: { numeric: true },
    cell: ({ getValue }) => formatPaise(getValue<number>()),
  },
  {
    accessorKey: "dayChangePct",
    header: "1D %",
    meta: { numeric: true },
    cell: ({ getValue }) => {
      const delta = formatSignedDelta(getValue<number>(), 2);
      return (
        <span
          className={`relative ${
            delta.direction === "up"
              ? "text-up"
              : delta.direction === "down"
                ? "text-down"
                : "text-text-muted"
          }`}
        >
          <span aria-hidden="true">{delta.text}</span>
          <span className="sr-only">{delta.ariaLabel}</span>
        </span>
      );
    },
  },
  {
    accessorKey: "terPct",
    header: "TER",
    meta: { numeric: true },
    cell: ({ getValue }) => formatPercent(getValue<number>()),
  },
  {
    accessorKey: "aumCr",
    header: "AUM (Cr)",
    meta: { numeric: true },
    cell: ({ getValue }) => `₹${getValue<number>().toLocaleString("en-IN")}`,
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

export function GalleryPage() {
  const { push } = useToast();
  const [search, setSearch] = useState("");
  const [category, setCategory] = useState<string>("ALL");
  const [signalFilter, setSignalFilter] = useState<"ALL" | "BUY" | "HOLD" | "SKIP">("ALL");
  const [timeframe, setTimeframe] = useState<Timeframe>("6M");
  const [budget, setBudget] = useState("30000");
  const [planName, setPlanName] = useState("Nifty 50 + Next 50 Dip SIP");
  const [assetClass, setAssetClass] = useState("equity");
  const [shadowMode, setShadowMode] = useState(true);
  const [cadence, setCadence] = useState<"1D" | "1W" | "1M">("1D");
  const [modalOpen, setModalOpen] = useState(false);
  const [drawerOpen, setDrawerOpen] = useState(false);

  const filteredRows = useMemo(() => {
    const q = search.trim().toLowerCase();
    return GALLERY_ROWS_5000.filter((row) => {
      if (category !== "ALL" && row.category !== category) return false;
      if (signalFilter !== "ALL" && row.signal !== signalFilter) return false;
      if (q && !row.symbol.toLowerCase().includes(q) && !row.name.toLowerCase().includes(q)) {
        return false;
      }
      return true;
    });
  }, [category, search, signalFilter]);

  const visibleCandles = useMemo(() => {
    const limit = TIMEFRAME_BARS[timeframe];
    return SAMPLE_CANDLES.slice(-limit);
  }, [timeframe]);

  const visibleCandleTimes = useMemo(
    () => new Set(visibleCandles.map((c) => c.time)),
    [visibleCandles],
  );

  const visibleMarkers = useMemo(
    () => SAMPLE_MARKERS.filter((m) => visibleCandleTimes.has(m.time)),
    [visibleCandleTimes],
  );

  const visibleSmas = useMemo(
    () =>
      SAMPLE_SMAS.map((sma) => ({
        label: sma.label,
        points: sma.points.filter((pt) => visibleCandleTimes.has(pt.time)),
      })),
    [visibleCandleTimes],
  );

  return (
    <div className="space-y-8">
      <header className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="font-display text-page font-bold text-text-heading">Component Gallery</h1>
          <p className="mt-1 text-body text-text-muted">
            Interactive reference for INSIDER primitives, 5,000-row virtualised data tables, and
            financial charts across dark and light themes.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <Button size="sm" variant="secondary" onClick={() => setModalOpen(true)}>
            Open Modal
          </Button>
          <Button size="sm" variant="secondary" onClick={() => setDrawerOpen(true)}>
            Open Drawer
          </Button>
          <Button
            size="sm"
            variant="primary"
            onClick={() =>
              push({
                title: "Gallery toast verified",
                description: "Toast notifications are announced via aria-live.",
                tone: "success",
              })
            }
          >
            Test Toast
          </Button>
        </div>
      </header>

      {/* Section 1: KPI Stat Cards */}
      <section aria-labelledby="gallery-kpis" className="space-y-3">
        <h2 id="gallery-kpis" className="text-section font-semibold text-text-heading">
          KPI Stat Cards
        </h2>
        <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
          <StatCard
            label="Paper Portfolio Value"
            value={formatInr("278100.50")}
            delta="7.21"
            subtitle="Outperformance vs baseline monthly SIP"
            sparkline={[240, 248, 244, 255, 268, 278]}
          />
          <StatCard
            label="Carry-Forward Cash Pool"
            value={formatInr("4500")}
            delta="0.00"
            subtitle="3 skipped sessions — deploys at 15:20 IST"
          />
          <StatCard
            label="Realised Max Drawdown"
            value="-3.20%"
            delta="-0.40"
            subtitle="Rolling 180 trading days"
            sparkline={[0, -1.4, -0.6, -3.2, -1.9, -0.4]}
          />
        </div>
      </section>

      {/* Section 2: 5,000-row Virtualised Data Table */}
      <section aria-labelledby="gallery-table" className="space-y-3">
        <div className="flex flex-wrap items-baseline justify-between gap-2">
          <h2 id="gallery-table" className="text-section font-semibold text-text-heading">
            Virtualised DataTable (5,000 rows)
          </h2>
          <span className="font-mono text-label tabular-nums text-text-muted">
            Showing {filteredRows.length.toLocaleString("en-IN")} of{" "}
            {GALLERY_ROWS_5000.length.toLocaleString("en-IN")} ETF rows
          </span>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <div className="min-w-[280px] flex-1">
            <FilterBar
              search={search}
              onSearchChange={setSearch}
              searchPlaceholder="Search symbol or ETF name..."
              chips={[
                { id: "ALL", label: "All Categories", active: category === "ALL" },
                { id: "Equity", label: "Equity", active: category === "Equity" },
                { id: "Gold", label: "Gold", active: category === "Gold" },
                { id: "Debt", label: "Debt", active: category === "Debt" },
                {
                  id: "International",
                  label: "International",
                  active: category === "International",
                },
              ]}
              onToggleChip={(id) => setCategory(id)}
              onReset={() => {
                setSearch("");
                setCategory("ALL");
                setSignalFilter("ALL");
              }}
            />
          </div>
          <SegmentedControl
            aria-label="Signal filter"
            value={signalFilter}
            onValueChange={setSignalFilter}
            options={[
              { value: "ALL", label: "All Signals" },
              { value: "BUY", label: "BUY" },
              { value: "HOLD", label: "HOLD" },
              { value: "SKIP", label: "SKIP" },
            ]}
          />
        </div>

        <DataTable
          data={filteredRows}
          columns={SCREENER_COLUMNS}
          exportFilename="insider-etf-screener.csv"
          maxHeight={380}
          emptyTitle="No ETFs match the current filters"
          emptyDescription="Reset the search or category chips to view all 5,000 rows."
        />
      </section>

      {/* Section 3: Financial & ML Charts */}
      <section aria-labelledby="gallery-charts" className="space-y-4">
        <h2 id="gallery-charts" className="text-section font-semibold text-text-heading">
          Charts & Visual Diagnostics
        </h2>
        <div className="grid grid-cols-1 gap-4 xl:grid-cols-2">
          <PriceChart
            title="NIFTYBEES — Daily OHLCV"
            subtitle="Lightweight Charts canvas with dip-buy markers & View as table"
            candles={visibleCandles}
            smas={visibleSmas}
            markers={visibleMarkers}
            actions={
              <div role="group" aria-label="Price chart timeframe" className="inline-flex gap-1">
                {(["1M", "3M", "6M", "ALL"] as const).map((tf) => (
                  <button
                    key={tf}
                    type="button"
                    aria-pressed={timeframe === tf}
                    onClick={() => setTimeframe(tf)}
                    className={`rounded-control border px-2 py-0.5 text-label font-medium transition-colors ${
                      timeframe === tf
                        ? "border-accent bg-raised text-text-heading"
                        : "border-border text-text-muted hover:text-text-heading"
                    }`}
                  >
                    {tf}
                  </button>
                ))}
              </div>
            }
          />
          <EquityCurve
            title="Dip SIP vs Baseline Equity Curve"
            subtitle="Paper ledger cumulative value (₹)"
            data={SAMPLE_EQUITY_CURVE}
          />
          <HeatmapCalendar title="November 2026 Decision Calendar" days={SAMPLE_HEATMAP_DAYS} />
          <CalibrationCurve title="Shadow Model Calibration" bins={SAMPLE_CALIBRATION_BINS} />
          <ConfusionMatrix title="ML Gate Confusion Matrix" tp={94} fp={18} fn={21} tn={142} />
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <Gauge label="Daily Capital Deployed" value={68} max={100} unit="%" />
            <Gauge label="Risk Limit Utilisation" value={88} max={100} unit="%" />
            <div className="rounded-panel border border-border bg-panel p-4 sm:col-span-2">
              <div className="mb-2 text-label font-medium uppercase tracking-wider text-text-muted">
                Inline Sparklines
              </div>
              <div className="flex flex-wrap items-center gap-6">
                <div className="flex items-center gap-2">
                  <span className="text-label text-text-muted">Uptrend</span>
                  <Sparkline data={[10, 10.6, 10.4, 11.2, 12.1, 13.0]} tone="up" />
                </div>
                <div className="flex items-center gap-2">
                  <span className="text-label text-text-muted">Downtrend</span>
                  <Sparkline data={[13.0, 12.4, 12.6, 11.8, 11.1, 10.5]} tone="down" />
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Section 4: Primitives & Form Controls */}
      <section aria-labelledby="gallery-primitives" className="space-y-4">
        <h2 id="gallery-primitives" className="text-section font-semibold text-text-heading">
          Primitives & Form Controls
        </h2>
        <div className="grid grid-cols-1 gap-4 rounded-panel border border-border bg-panel p-4 md:grid-cols-2">
          <Input
            label="Plan Name"
            value={planName}
            onChange={(e) => setPlanName(e.target.value)}
            helperText="Displayed on ledger and audit records"
          />
          <NumberInput
            label="Monthly SIP Budget"
            value={budget}
            onValueChange={setBudget}
            helperText="Indian comma grouping formats on blur"
          />
          <Select
            label="Primary Asset Class"
            value={assetClass}
            onValueChange={setAssetClass}
            options={[
              { value: "equity", label: "Equity Index ETFs" },
              { value: "gold", label: "Gold ETFs" },
              { value: "debt", label: "Debt & Liquid ETFs" },
            ]}
          />
          <div className="space-y-1">
            <span className="block text-label font-medium text-text-primary">Cadence</span>
            <SegmentedControl
              aria-label="Cadence selector"
              value={cadence}
              onValueChange={setCadence}
              options={[
                { value: "1D", label: "Daily" },
                { value: "1W", label: "Weekly" },
                { value: "1M", label: "Monthly" },
              ]}
            />
          </div>
          <Toggle
            label="ML Shadow Scoring"
            description="Record predictions without gating orders"
            checked={shadowMode}
            onCheckedChange={setShadowMode}
          />
          <div className="flex flex-wrap items-center gap-2">
            <Button variant="primary">Primary</Button>
            <Button variant="secondary">Secondary</Button>
            <Button variant="ghost">Ghost</Button>
            <Button variant="danger">Danger</Button>
            <Tooltip content="Reload live configuration snapshot">
              <IconButton aria-label="Reload config" variant="secondary">
                <RefreshCw className="h-4 w-4" />
              </IconButton>
            </Tooltip>
            <Tooltip content="Open settings">
              <IconButton aria-label="Settings info" variant="ghost">
                <Settings className="h-4 w-4" />
              </IconButton>
            </Tooltip>
          </div>
        </div>

        <Tabs defaultValue="audit">
          <TabsList>
            <TabsTrigger value="audit">Audit & Timeline (3)</TabsTrigger>
            <TabsTrigger value="diff">Config Diff & Payload</TabsTrigger>
            <TabsTrigger value="states">Loading / Empty / Error</TabsTrigger>
          </TabsList>
          <TabsContent value="audit">
            <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
              <Timeline events={SAMPLE_TIMELINE_EVENTS} />
              <KeyValueList
                items={[
                  { label: "Broker", value: "PaperBroker" },
                  { label: "Config Version", value: "v14" },
                  { label: "Decision Window", value: "15:20 IST" },
                  { label: "Idempotency Key", value: "plan-1:2026-12-11", tone: "up" },
                ]}
              />
            </div>
          </TabsContent>
          <TabsContent value="diff">
            <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
              <DiffViewer entries={SAMPLE_CONFIG_DIFF} />
              <CodeBlock
                code={JSON.stringify(
                  { symbol: "NIFTYBEES", qty: 11, limit_paise: 26845, mode: "PAPER" },
                  null,
                  2,
                )}
              />
            </div>
          </TabsContent>
          <TabsContent value="states">
            <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
              <div className="rounded-panel border border-border bg-panel p-4">
                <Skeleton lines={3} />
              </div>
              <EmptyState
                title="No positions yet"
                description="Execute a dry-run to preview paper allocations."
              />
              <ErrorState
                message="Circuit breaker is open; skipping run safely."
                correlationId="cid-gallery-01"
                onRetry={() => push({ title: "Retried quote fetch", tone: "info" })}
              />
            </div>
          </TabsContent>
        </Tabs>
      </section>

      <Modal
        open={modalOpen}
        onOpenChange={setModalOpen}
        title="Dry-Run Preview"
        description="Deterministic simulation using today's 15:20 IST snapshot."
        footer={
          <>
            <Button variant="secondary" onClick={() => setModalOpen(false)}>
              Close
            </Button>
            <Button variant="primary" onClick={() => setModalOpen(false)}>
              Acknowledge
            </Button>
          </>
        }
      >
        <p className="text-body text-text-muted">
          NIFTYBEES (-0.62%) and JUNIORBEES (-1.14%) qualify for dip deployment under PaperBroker.
        </p>
      </Modal>

      <Drawer
        open={drawerOpen}
        onOpenChange={setDrawerOpen}
        title="Decision Audit Drawer"
        description="Read-only snapshot attached to audit_events."
      >
        <KeyValueList
          items={[
            { label: "Decision ID", value: "dec-20261211-01" },
            { label: "Config Hash", value: "sha256:9d4a...1b0e" },
            { label: "Total Fees", value: "₹4.18", tone: "warn" },
          ]}
        />
      </Drawer>
    </div>
  );
}
