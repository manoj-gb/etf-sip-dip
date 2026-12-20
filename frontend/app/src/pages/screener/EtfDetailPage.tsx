import { useQuery } from "@tanstack/react-query";
import { ArrowLeft } from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { ApiError, apiFetch } from "../../api/client";
import { useAction } from "../../api/useAction";
import type { components } from "../../api/generated/screener";
import {
  Badge,
  Button,
  EmptyState,
  KeyValueList,
  PriceChart,
  SegmentedControl,
  StatCard,
  Tabs,
  TabsContent,
  TabsList,
  TabsTrigger,
  type CandlePoint,
  StickyActionBar,
  type SmaOverlay,
} from "../../design-system";
import { useMotionTokens } from "../../design-system/MotionProvider";
import { rememberRecentEtf } from "../../lib/recentEtfs";
import { metricText, PageHeader, percentText, QueryGate } from "../page-kit";

type EtfDetail = components["schemas"]["EtfDetail"] & { liquidity_warning?: boolean };

interface BarRow {
  date: string;
  open: string | number;
  high: string | number;
  low: string | number;
  close: string | number;
}

interface TrackingRow {
  date: string;
  tracking_diff_pct: string | number;
}

const KEY_STATS = [
  ["aum_inr", "AUM", "inr"],
  ["expense_ratio_pct", "Expense ratio", "pct"],
  ["tracking_error", "Tracking error", "pct"],
  ["tracking_diff_1y", "Tracking difference 1Y", "pct"],
  ["sharpe", "Sharpe", "ratio"],
  ["max_dd", "Max drawdown", "pct"],
  ["beta", "Beta", "ratio"],
  ["week52_pos", "52-week position", "ratio"],
] as const;

const METRIC_TABS: Record<string, readonly string[]> = {
  Returns: [
    "return_1d",
    "return_1w",
    "return_1m",
    "return_3m",
    "return_6m",
    "return_1y",
    "cagr_3y",
    "cagr_5y",
  ],
  Risk: ["vol", "sharpe", "sortino", "beta", "alpha", "max_dd"],
  Liquidity: ["avg_traded_value_3m", "premium_pct", "aum_inr"],
  "Dip history": ["dip_freq_60d"],
};

function toNumber(value: string | number): number {
  const parsed = typeof value === "number" ? value : Number(value);
  return Number.isFinite(parsed) ? parsed : 0;
}

function smaOverlay(
  candles: readonly CandlePoint[],
  window: number,
  label: string,
): SmaOverlay | null {
  if (candles.length < window) return null;
  const points = [];
  for (let index = window - 1; index < candles.length; index += 1) {
    const slice = candles.slice(index - window + 1, index + 1);
    const avg = slice.reduce((sum, candle) => sum + candle.close, 0) / window;
    points.push({ time: candles[index]!.time, value: avg });
  }
  return { label, points };
}

export function EtfDetailPage() {
  const { symbol = "" } = useParams();
  const [interval, setInterval] = useState<"1d" | "1w" | "1m">("1d");
  const [range, setRange] = useState<"1D" | "1W" | "1M" | "1Y" | "5Y">("1D");
  const [basketNote, setBasketNote] = useState<string | null>(null);
  const motion = useMotionTokens();

  const detailQuery = useQuery({
    queryKey: ["etfs", "detail", symbol],
    enabled: Boolean(symbol),
    queryFn: ({ signal }) => apiFetch<EtfDetail>(`/etfs/${encodeURIComponent(symbol)}`, { signal }),
  });

  const barsQuery = useQuery({
    queryKey: ["etfs", "bars", symbol, interval],
    enabled: Boolean(symbol),
    queryFn: ({ signal }) =>
      apiFetch<{ items: BarRow[] }>(
        `/etfs/${encodeURIComponent(symbol)}/bars?interval=${interval}`,
        { signal },
      ),
  });

  const trackingQuery = useQuery({
    queryKey: ["etfs", "tracking", symbol],
    enabled: Boolean(symbol),
    queryFn: ({ signal }) =>
      apiFetch<{ items: TrackingRow[] }>(`/etfs/${encodeURIComponent(symbol)}/tracking`, {
        signal,
      }),
  });

  const basketAction = useAction<void, unknown>({
    actionKey: `etf-basket-${symbol}`,
    fn: (_input, ctx) =>
      apiFetch(`/etfs/${encodeURIComponent(symbol)}/basket`, {
        method: "POST",
        idempotencyKey: ctx.idempotencyKey,
      }),
    onSuccess: () => setBasketNote("Added to the SIP basket draft with weight 0."),
    onError: (err) => setBasketNote(err.message),
  });

  useEffect(() => {
    if (detailQuery.data?.symbol) {
      rememberRecentEtf(
        { symbol: detailQuery.data.symbol, name: detailQuery.data.name },
        motion.recentEtfLimit,
      );
    }
  }, [detailQuery.data, motion.recentEtfLimit]);

  const candles = useMemo<CandlePoint[]>(() => {
    let rows = barsQuery.data?.items ?? [];
    if (range === "1Y") rows = rows.slice(-252);
    if (range === "5Y") rows = rows.slice(-60);
    return rows.map((row) => ({
      time: row.date,
      open: toNumber(row.open),
      high: toNumber(row.high),
      low: toNumber(row.low),
      close: toNumber(row.close),
    }));
  }, [barsQuery.data, range]);

  const smas = useMemo(
    () =>
      [
        smaOverlay(candles, 10, "SMA 10"),
        smaOverlay(candles, 50, "SMA 50"),
        smaOverlay(candles, 200, "SMA 200"),
      ].filter((item): item is SmaOverlay => item !== null),
    [candles],
  );

  if (!symbol) {
    return (
      <EmptyState
        title="Choose an ETF"
        description="Open an ETF from the screener to see prices and metrics."
      />
    );
  }

  if (detailQuery.error instanceof ApiError && detailQuery.error.status === 404) {
    return (
      <EmptyState
        title={`No ETF named ${symbol}`}
        description="It is not in the current NSE universe."
      />
    );
  }

  const detail = detailQuery.data;
  const day = detail?.metrics?.return_1d;

  return (
    <div className="space-y-6 pb-20 sm:pb-0">
      <Link
        to="/screener"
        className="inline-flex items-center gap-1 text-label text-accent-text hover:underline"
      >
        <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
        Back to Screener
      </Link>

      <QueryGate
        isPending={detailQuery.isPending}
        error={detailQuery.error}
        onRetry={() => void detailQuery.refetch()}
        pendingLabel={`Loading ${symbol}`}
      >
        {detail && (
          <>
            <PageHeader
              title={detail.name || detail.symbol || symbol}
              description={`${detail.symbol} · ${detail.category} · ${detail.underlying_index || "no index"}`}
              actions={
                <Button
                  variant="primary"
                  size="sm"
                  loading={basketAction.isPending}
                  onClick={() => basketAction.execute()}
                >
                  Add to basket
                </Button>
              }
            />
            <p className="text-table text-text-muted">
              Day change {day ? percentText(day.value, { showSign: true }) : "n/a"} · Premium{" "}
              {metricText(detail.metrics?.premium_pct, "pct")}
              {detail.liquidity_warning ? " · thin liquidity" : ""}
            </p>
            {basketNote && <p className="text-table text-text-primary">{basketNote}</p>}

            <div className="grid grid-cols-1 gap-4 xl:grid-cols-3">
              <div className="space-y-3 xl:col-span-2">
                <SegmentedControl
                  aria-label="Price range"
                  value={range}
                  onValueChange={(value) => {
                    setRange(value);
                    setInterval(
                      value === "1W" ? "1w" : value === "1M" || value === "5Y" ? "1m" : "1d",
                    );
                  }}
                  options={[
                    { value: "1D", label: "1D" },
                    { value: "1W", label: "1W" },
                    { value: "1M", label: "1M" },
                    { value: "1Y", label: "1Y" },
                    { value: "5Y", label: "5Y" },
                  ]}
                />
                <PriceChart
                  title={`${symbol} candles`}
                  subtitle={`${interval} bars with SMA 10 / 50 / 200`}
                  candles={candles}
                  smas={smas}
                  isLoading={barsQuery.isPending}
                  error={barsQuery.error ? String((barsQuery.error as Error).message) : null}
                  onRetry={() => void barsQuery.refetch()}
                />
              </div>
              <div className="space-y-3">
                <div className="grid grid-cols-2 gap-3">
                  {KEY_STATS.map(([key, label, unit]) => (
                    <StatCard
                      key={key}
                      label={label}
                      value={metricText(detail.metrics?.[key], unit)}
                    />
                  ))}
                </div>
                <KeyValueList
                  items={[
                    { label: "AMC", value: detail.amc || "n/a" },
                    { label: "ISIN", value: detail.isin || "n/a" },
                    { label: "Status", value: detail.status || "n/a" },
                  ]}
                />
                <p className="text-label text-text-muted">
                  Holdings are not in the NSE or AMFI files we store.
                </p>
              </div>
            </div>

            <section className="rounded-panel border border-border bg-panel p-4">
              <h2 className="text-section font-semibold text-text-heading">
                Tracking versus {detail.underlying_index || "the index"}
              </h2>
              {(trackingQuery.data?.items ?? []).length < 2 ? (
                <p className="mt-2 text-table text-text-muted">No index series for this ETF yet.</p>
              ) : (
                <p className="mt-2 tabular-nums-mono text-table text-text-primary">
                  Latest gap{" "}
                  {percentText(trackingQuery.data?.items.at(-1)?.tracking_diff_pct, {
                    showSign: true,
                  })}
                </p>
              )}
            </section>

            <Tabs defaultValue="Returns">
              <TabsList>
                {Object.keys(METRIC_TABS).map((name) => (
                  <TabsTrigger key={name} value={name}>
                    {name}
                  </TabsTrigger>
                ))}
              </TabsList>
              {Object.entries(METRIC_TABS).map(([name, keys]) => (
                <TabsContent key={name} value={name}>
                  <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
                    {keys.map((key) => {
                      const metric = detail.metrics?.[key];
                      const unit =
                        metric?.unit === "inr" ? "inr" : metric?.unit === "ratio" ? "ratio" : "pct";
                      return <StatCard key={key} label={key} value={metricText(metric, unit)} />;
                    })}
                  </div>
                  {name === "Dip history" && (
                    <p className="mt-3 text-table text-text-muted">
                      Dip frequency is the share of sessions whose close was below the previous
                      close.
                    </p>
                  )}
                </TabsContent>
              ))}
            </Tabs>
            {detail.liquidity_warning && <Badge tone="warn">Thin liquidity</Badge>}
            <StickyActionBar>
              <Button
                variant="primary"
                size="sm"
                loading={basketAction.isPending}
                onClick={() => basketAction.execute()}
              >
                Add to basket
              </Button>
            </StickyActionBar>
          </>
        )}
      </QueryGate>
    </div>
  );
}
