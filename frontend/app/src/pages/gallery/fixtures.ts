import type {
  CalibrationBin,
  CandlePoint,
  DiffEntry,
  EquityPoint,
  HeatmapDay,
  PriceMarker,
  SmaOverlay,
  TimelineEvent,
} from "../../design-system";

export interface ScreenerEtfRow {
  id: string;
  symbol: string;
  name: string;
  category: "Equity" | "Debt" | "Gold" | "International";
  ltpPaise: number;
  dayChangePct: number;
  terPct: number;
  aumCr: number;
  trackingErrorPct: number;
  signal: "BUY" | "SKIP" | "HOLD";
}

const BASE_ETFS: ReadonlyArray<Omit<ScreenerEtfRow, "id">> = [
  {
    symbol: "NIFTYBEES",
    name: "Nippon India ETF Nifty 50 BeES",
    category: "Equity",
    ltpPaise: 26845,
    dayChangePct: -0.62,
    terPct: 0.04,
    aumCr: 34210,
    trackingErrorPct: 0.03,
    signal: "BUY",
  },
  {
    symbol: "JUNIORBEES",
    name: "Nippon India ETF Nifty Next 50",
    category: "Equity",
    ltpPaise: 71820,
    dayChangePct: -1.14,
    terPct: 0.12,
    aumCr: 6150,
    trackingErrorPct: 0.08,
    signal: "BUY",
  },
  {
    symbol: "GOLDBEES",
    name: "Nippon India ETF Gold BeES",
    category: "Gold",
    ltpPaise: 6245,
    dayChangePct: 0.48,
    terPct: 0.79,
    aumCr: 15840,
    trackingErrorPct: 0.15,
    signal: "HOLD",
  },
  {
    symbol: "LIQUIDBEES",
    name: "Nippon India ETF Nifty 1D Rate Liquid",
    category: "Debt",
    ltpPaise: 100000,
    dayChangePct: 0.01,
    terPct: 0.65,
    aumCr: 11290,
    trackingErrorPct: 0.01,
    signal: "SKIP",
  },
  {
    symbol: "MID150BEES",
    name: "Nippon India ETF Nifty Midcap 150",
    category: "Equity",
    ltpPaise: 21490,
    dayChangePct: -0.91,
    terPct: 0.21,
    aumCr: 2890,
    trackingErrorPct: 0.11,
    signal: "BUY",
  },
  {
    symbol: "MON100",
    name: "Motilal Oswal Nasdaq 100 ETF",
    category: "International",
    ltpPaise: 16480,
    dayChangePct: 0.73,
    terPct: 0.58,
    aumCr: 8420,
    trackingErrorPct: 0.24,
    signal: "SKIP",
  },
  {
    symbol: "BANKBEES",
    name: "Nippon India ETF Nifty Bank BeES",
    category: "Equity",
    ltpPaise: 51930,
    dayChangePct: -0.35,
    terPct: 0.19,
    aumCr: 9120,
    trackingErrorPct: 0.06,
    signal: "HOLD",
  },
  {
    symbol: "GILT5YBEES",
    name: "Nippon India ETF Nifty 5 Yr Benchmark G-Sec",
    category: "Debt",
    ltpPaise: 5840,
    dayChangePct: 0.08,
    terPct: 0.1,
    aumCr: 1940,
    trackingErrorPct: 0.04,
    signal: "HOLD",
  },
];

/**
 * Deterministic generator for benchmarking virtualised DataTable up to 5,000+ rows.
 */
export function generateScreenerRows(count: number): ScreenerEtfRow[] {
  const rows: ScreenerEtfRow[] = [];
  for (let i = 0; i < count; i++) {
    const base = BASE_ETFS[i % BASE_ETFS.length]!;
    const cycle = Math.floor(i / BASE_ETFS.length);
    const symbol = cycle === 0 ? base.symbol : `${base.symbol}-${String(cycle).padStart(3, "0")}`;
    const jitter = ((i * 37) % 41) - 20;
    const ltpPaise = Math.max(500, base.ltpPaise + jitter * 15);
    const dayChangePct = Number((base.dayChangePct + jitter * 0.04).toFixed(2));
    rows.push({
      id: `etf-${i}`,
      symbol,
      name: cycle === 0 ? base.name : `${base.name} Series ${cycle}`,
      category: base.category,
      ltpPaise,
      dayChangePct,
      terPct: base.terPct,
      aumCr: Math.max(50, base.aumCr - cycle * 12),
      trackingErrorPct: base.trackingErrorPct,
      signal: dayChangePct <= -0.5 ? "BUY" : dayChangePct >= 0.4 ? "SKIP" : "HOLD",
    });
  }
  return rows;
}

export const SAMPLE_CANDLES: CandlePoint[] = (() => {
  const bars: CandlePoint[] = [];
  let close = 252.0;
  const start = new Date(Date.UTC(2026, 0, 2));
  for (let i = 0; i < 180; i++) {
    const d = new Date(start.getTime() + i * 86_400_000);
    const dow = d.getUTCDay();
    if (dow === 0 || dow === 6) continue;
    const wave = Math.sin(i * 0.23) * 1.9 + Math.cos(i * 0.07) * 1.1;
    const open = Number(close.toFixed(2));
    close = Number(Math.max(220, open + wave * 0.65).toFixed(2));
    const high = Number((Math.max(open, close) + 1.1 + (i % 5) * 0.25).toFixed(2));
    const low = Number((Math.min(open, close) - 1.0 - (i % 4) * 0.25).toFixed(2));
    bars.push({
      time: d.toISOString().slice(0, 10),
      open,
      high,
      low,
      close,
    });
  }
  return bars;
})();

export const SAMPLE_MARKERS: PriceMarker[] = SAMPLE_CANDLES.filter(
  (c, idx) => c.close < c.open - 0.8 || idx % 17 === 0,
).map((c) =>
  c.close < c.open - 0.8
    ? { time: c.time, kind: "buy", text: "BUY" }
    : { time: c.time, kind: "skip", text: "SKIP" },
);

export const SAMPLE_SMAS: SmaOverlay[] = [
  {
    label: "SMA 10",
    points: SAMPLE_CANDLES.slice(9).map((c, idx) => {
      const window = SAMPLE_CANDLES.slice(idx, idx + 10);
      const avg = window.reduce((sum, item) => sum + item.close, 0) / window.length;
      return { time: c.time, value: Number(avg.toFixed(2)) };
    }),
  },
];

export const SAMPLE_EQUITY_CURVE: EquityPoint[] = [
  { date: "2026-01", dipSip: 100_000, invested: 100_000, benchmark: 100_000 },
  { date: "2026-02", dipSip: 132_400, invested: 128_000, benchmark: 130_100 },
  { date: "2026-03", dipSip: 168_900, invested: 156_000, benchmark: 162_500 },
  { date: "2026-04", dipSip: 194_200, invested: 184_000, benchmark: 186_000 },
  { date: "2026-05", dipSip: 235_600, invested: 212_000, benchmark: 221_800 },
  { date: "2026-06", dipSip: 278_100, invested: 240_000, benchmark: 259_400 },
];

export const SAMPLE_HEATMAP_DAYS: HeatmapDay[] = (() => {
  const days: HeatmapDay[] = [];
  const statuses: Array<HeatmapDay["status"]> = ["buy", "buy", "skip", "forced", "buy", "skip"];
  for (let d = 1; d <= 30; d++) {
    const date = `2026-11-${String(d).padStart(2, "0")}`;
    const status: HeatmapDay["status"] =
      d % 7 === 0 || d % 7 === 6 ? "holiday" : statuses[d % statuses.length]!;
    days.push({
      date,
      status,
      amountInr: status === "buy" ? "3000" : status === "forced" ? "4500" : undefined,
      note:
        status === "buy"
          ? "Dip -0.84%"
          : status === "forced"
            ? "Max carry days reached"
            : status === "skip"
              ? "Up +0.61%, carried forward"
              : "Weekend / NSE holiday",
    });
  }
  return days;
})();

export const SAMPLE_CALIBRATION_BINS: CalibrationBin[] = [
  { predicted: 0.12, observed: 0.1, count: 44 },
  { predicted: 0.28, observed: 0.31, count: 62 },
  { predicted: 0.51, observed: 0.49, count: 81 },
  { predicted: 0.72, observed: 0.68, count: 55 },
  { predicted: 0.89, observed: 0.86, count: 33 },
];

export const SAMPLE_TIMELINE_EVENTS: TimelineEvent[] = [
  {
    id: "evt-1",
    timestamp: "2026-12-11T09:50:00Z",
    title: "Market snapshot captured (15:00 IST)",
    detail: "NIFTYBEES -0.62% vs prev close; circuit breakers closed",
    tone: "info",
    correlationId: "cid-snap-101",
  },
  {
    id: "evt-2",
    timestamp: "2026-12-11T09:50:04Z",
    title: "Dip rule triggered — BUY ₹3,000",
    detail: "Carry-forward pool ₹1,500 + daily budget ₹1,500 split 60/40",
    tone: "up",
    correlationId: "cid-dec-102",
  },
  {
    id: "evt-3",
    timestamp: "2026-12-11T09:50:05Z",
    title: "PaperBroker filled 2 orders",
    detail: "Brokerage + STT + stamp + GST ₹4.18 recorded in sip.fills",
    tone: "neutral",
    correlationId: "cid-fill-103",
  },
];

export const SAMPLE_CONFIG_DIFF: DiffEntry[] = [
  { path: "sip.monthly_budget_inr", before: "30000", after: "35000" },
  { path: "dip_rules.min_drop_pct", before: "0.0", after: "0.5" },
  { path: "dip_rules.force_deploy_last_n_days", before: "2", after: "2" },
  { path: "schedule.decision_window_start", before: "15:00", after: "15:00" },
];
