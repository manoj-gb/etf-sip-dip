import {
  CandlestickSeries,
  ColorType,
  createChart,
  createSeriesMarkers,
  LineSeries,
  type IChartApi,
  type SeriesMarker,
  type Time,
} from "lightweight-charts";
import { useEffect, useRef, type ReactNode } from "react";
import { formatInr } from "../../lib/format";
import { useTheme } from "../ThemeProvider";
import { getChartTheme } from "../tokens";
import { ChartContainer } from "./ChartContainer";

export interface CandlePoint {
  time: string; // YYYY-MM-DD
  open: number;
  high: number;
  low: number;
  close: number;
}

export interface SmaOverlay {
  label: string;
  points: readonly { time: string; value: number }[];
}

export interface PriceMarker {
  time: string;
  kind: "buy" | "skip";
  text: string;
}

export interface PriceChartProps {
  title: string;
  subtitle?: string;
  candles: readonly CandlePoint[];
  smas?: readonly SmaOverlay[];
  markers?: readonly PriceMarker[];
  height?: number;
  actions?: ReactNode;
  isLoading?: boolean;
  error?: string | null;
  onRetry?: () => void;
}

interface PriceChartCanvasProps {
  title: string;
  candles: readonly CandlePoint[];
  smas: readonly SmaOverlay[];
  markers: readonly PriceMarker[];
  height: number;
}

/**
 * Isolated canvas host so toggling ChartContainer's "View as table" cleanly
 * tears down and re-initialises the lightweight-charts instance.
 */
function PriceChartCanvas({ title, candles, smas, markers, height }: PriceChartCanvasProps) {
  const { resolvedTheme } = useTheme();
  const hostRef = useRef<HTMLDivElement>(null);
  const chartRef = useRef<IChartApi | null>(null);

  useEffect(() => {
    const container = hostRef.current;
    if (!container || candles.length === 0) return;

    const palette = getChartTheme(resolvedTheme);
    const chart = createChart(container, {
      width: container.clientWidth || 600,
      height,
      layout: {
        background: { type: ColorType.Solid, color: palette.background },
        textColor: palette.text,
        fontFamily: palette.fontFamily,
      },
      grid: {
        vertLines: { color: palette.grid },
        horzLines: { color: palette.grid },
      },
      rightPriceScale: { borderColor: palette.border },
      timeScale: { borderColor: palette.border },
    });
    chartRef.current = chart;

    const candleSeries = chart.addSeries(CandlestickSeries, {
      upColor: palette.up,
      downColor: palette.down,
      borderVisible: false,
      wickUpColor: palette.up,
      wickDownColor: palette.down,
    });
    candleSeries.setData(candles.map((c) => ({ ...c, time: c.time as Time })));

    if (markers.length > 0) {
      const seriesMarkers: SeriesMarker<Time>[] = markers.map((m) => ({
        time: m.time as Time,
        position: m.kind === "buy" ? "belowBar" : "aboveBar",
        color: m.kind === "buy" ? palette.up : palette.down,
        shape: m.kind === "buy" ? "arrowUp" : "circle",
        text: m.text,
      }));
      createSeriesMarkers(candleSeries, seriesMarkers);
    }

    smas.forEach((sma, idx) => {
      const line = chart.addSeries(LineSeries, {
        color: palette.sma[idx % palette.sma.length],
        lineWidth: 2,
        priceLineVisible: false,
        title: sma.label,
      });
      line.setData(sma.points.map((pt) => ({ time: pt.time as Time, value: pt.value })));
    });

    chart.timeScale().fitContent();

    const observer =
      typeof ResizeObserver !== "undefined"
        ? new ResizeObserver((entries) => {
            const width = entries[0]?.contentRect.width;
            if (width && width > 0) {
              chart.applyOptions({ width });
            }
          })
        : null;
    observer?.observe(container);

    return () => {
      observer?.disconnect();
      chart.remove();
      chartRef.current = null;
    };
  }, [candles, height, markers, resolvedTheme, smas]);

  return (
    <div
      ref={hostRef}
      data-testid="price-chart-host"
      style={{ height }}
      className="w-full"
      aria-label={`${title} price chart`}
    />
  );
}

/**
 * TradingView lightweight-charts v5 candlestick chart with SMA overlays,
 * buy/skip markers, live dark/light re-theming, and a "View as table" fallback.
 */
export function PriceChart({
  title,
  subtitle,
  candles,
  smas = [],
  markers = [],
  height = 280,
  actions,
  isLoading = false,
  error = null,
  onRetry,
}: PriceChartProps) {
  const tableRows = candles.map((c) => [
    c.time,
    formatInr(c.open.toFixed(2)),
    formatInr(c.high.toFixed(2)),
    formatInr(c.low.toFixed(2)),
    formatInr(c.close.toFixed(2)),
  ]);

  return (
    <ChartContainer
      title={title}
      subtitle={subtitle}
      actions={actions}
      isLoading={isLoading}
      error={error}
      onRetry={onRetry}
      isEmpty={candles.length === 0}
      tableHeaders={["Date", "Open", "High", "Low", "Close"]}
      tableRows={tableRows}
    >
      <PriceChartCanvas
        title={title}
        candles={candles}
        smas={smas}
        markers={markers}
        height={height}
      />
    </ChartContainer>
  );
}
