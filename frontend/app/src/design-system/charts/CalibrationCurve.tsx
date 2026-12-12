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
import { useTheme } from "../ThemeProvider";
import { getChartTheme } from "../tokens";
import { ChartContainer } from "./ChartContainer";

export interface CalibrationBin {
  predicted: number; // 0..1
  observed: number; // 0..1
  count: number;
}

export function CalibrationCurve({
  title,
  bins,
  height = 220,
}: {
  title: string;
  bins: readonly CalibrationBin[];
  height?: number;
}) {
  const { resolvedTheme } = useTheme();
  const palette = getChartTheme(resolvedTheme);

  const chartData = bins.map((b) => ({
    predicted: Number(b.predicted.toFixed(2)),
    observed: Number(b.observed.toFixed(2)),
    ideal: Number(b.predicted.toFixed(2)),
    count: b.count,
  }));

  const tableRows = bins.map((b) => [
    `${(b.predicted * 100).toFixed(0)}%`,
    `${(b.observed * 100).toFixed(1)}%`,
    String(b.count),
  ]);

  return (
    <ChartContainer
      title={title}
      isEmpty={bins.length === 0}
      tableHeaders={["Predicted Prob", "Observed Freq", "Samples"]}
      tableRows={tableRows}
    >
      <div style={{ height }} className="w-full min-w-0">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={chartData} margin={{ top: 8, right: 16, left: 4, bottom: 4 }}>
            <CartesianGrid strokeDasharray="3 3" stroke={palette.grid} />
            <XAxis
              dataKey="predicted"
              tick={{ fill: palette.text, fontSize: 11 }}
              stroke={palette.border}
            />
            <YAxis
              domain={[0, 1]}
              tick={{ fill: palette.text, fontSize: 11 }}
              stroke={palette.border}
            />
            <Tooltip
              contentStyle={{
                backgroundColor: palette.background,
                borderColor: palette.border,
                color: palette.heading,
                fontSize: 12,
              }}
            />
            <Legend wrapperStyle={{ fontSize: 12 }} />
            <Line
              type="linear"
              dataKey="ideal"
              name="Ideal (y = x)"
              stroke={palette.text}
              strokeDasharray="4 4"
              dot={false}
            />
            <Line
              type="monotone"
              dataKey="observed"
              name="Model Observed"
              stroke={palette.accent}
              strokeWidth={2}
              dot={{ r: 3 }}
            />
          </LineChart>
        </ResponsiveContainer>
      </div>
    </ChartContainer>
  );
}
