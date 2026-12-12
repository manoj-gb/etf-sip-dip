import type { ReactNode } from "react";
import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { formatInrCompact } from "../../lib/format";
import { useTheme } from "../ThemeProvider";
import { getChartTheme } from "../tokens";
import { ChartContainer } from "./ChartContainer";

export interface EquityPoint {
  date: string;
  dipSip: number;
  invested: number;
  benchmark?: number;
}

export interface EquityCurveProps {
  title: string;
  subtitle?: string;
  data: readonly EquityPoint[];
  height?: number;
  actions?: ReactNode;
  isLoading?: boolean;
  error?: string | null;
  onRetry?: () => void;
}

export function EquityCurve({
  title,
  subtitle,
  data,
  height = 240,
  actions,
  isLoading = false,
  error = null,
  onRetry,
}: EquityCurveProps) {
  const { resolvedTheme } = useTheme();
  const palette = getChartTheme(resolvedTheme);

  const hasBenchmark = data.some((d) => d.benchmark !== undefined);
  const headers = hasBenchmark
    ? ["Date", "Dip-SIP", "Invested", "Daily SIP"]
    : ["Date", "Dip-SIP", "Invested"];
  const rows = data.map((d) =>
    hasBenchmark
      ? [
          d.date,
          formatInrCompact(String(Math.round(d.dipSip))),
          formatInrCompact(String(Math.round(d.invested))),
          d.benchmark !== undefined ? formatInrCompact(String(Math.round(d.benchmark))) : "n/a",
        ]
      : [
          d.date,
          formatInrCompact(String(Math.round(d.dipSip))),
          formatInrCompact(String(Math.round(d.invested))),
        ],
  );

  return (
    <ChartContainer
      title={title}
      subtitle={subtitle}
      actions={actions}
      isLoading={isLoading}
      error={error}
      onRetry={onRetry}
      isEmpty={data.length === 0}
      tableHeaders={headers}
      tableRows={rows}
    >
      <div style={{ height }} className="w-full min-w-0">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={[...data]} margin={{ top: 8, right: 16, left: 8, bottom: 4 }}>
            <CartesianGrid strokeDasharray="3 3" stroke={palette.grid} />
            <XAxis
              dataKey="date"
              tick={{ fill: palette.text, fontSize: 11 }}
              stroke={palette.border}
            />
            <YAxis
              tick={{ fill: palette.text, fontSize: 11 }}
              stroke={palette.border}
              tickFormatter={(val: number) => formatInrCompact(String(Math.round(val)))}
            />
            <Tooltip
              contentStyle={{
                backgroundColor: palette.background,
                borderColor: palette.border,
                color: palette.heading,
                fontSize: 12,
              }}
              formatter={(value: unknown) => formatInrCompact(String(Math.round(Number(value))))}
            />
            <Legend wrapperStyle={{ fontSize: 12 }} />
            <Line
              type="monotone"
              dataKey="dipSip"
              name="Dip-SIP"
              stroke={palette.up}
              strokeWidth={2}
              dot={false}
            />
            <Line
              type="monotone"
              dataKey="invested"
              name="Invested"
              stroke={palette.text}
              strokeWidth={1.5}
              strokeDasharray="4 4"
              dot={false}
            />
            {hasBenchmark && (
              <Line
                type="monotone"
                dataKey="benchmark"
                name="Daily SIP"
                stroke={palette.accent}
                strokeWidth={1.5}
                dot={false}
              />
            )}
          </LineChart>
        </ResponsiveContainer>
      </div>
    </ChartContainer>
  );
}
