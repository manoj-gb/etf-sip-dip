import { useTheme } from "../ThemeProvider";
import { colorTokens } from "../tokens";

export interface SparklineProps {
  data: readonly number[];
  width?: number;
  height?: number;
  tone?: "auto" | "up" | "down" | "neutral";
  ariaLabel?: string;
}

export function Sparkline({
  data,
  width = 88,
  height = 24,
  tone = "auto",
  ariaLabel,
}: SparklineProps) {
  const { resolvedTheme } = useTheme();

  if (data.length < 2) {
    return null;
  }

  const min = Math.min(...data);
  const max = Math.max(...data);
  const span = max - min || 1;
  const pad = 2;

  const points = data
    .map((val, idx) => {
      const x = pad + (idx / (data.length - 1)) * (width - pad * 2);
      const y = height - pad - ((val - min) / span) * (height - pad * 2);
      return `${x.toFixed(1)},${y.toFixed(1)}`;
    })
    .join(" ");

  const resolvedTone =
    tone === "auto"
      ? data[data.length - 1] > data[0]
        ? "up"
        : data[data.length - 1] < data[0]
          ? "down"
          : "neutral"
      : tone;

  const stroke =
    resolvedTone === "up"
      ? colorTokens.up[resolvedTheme]
      : resolvedTone === "down"
        ? colorTokens.down[resolvedTheme]
        : colorTokens.textMuted[resolvedTheme];

  return (
    <svg
      width={width}
      height={height}
      viewBox={`0 0 ${width} ${height}`}
      role={ariaLabel ? "img" : undefined}
      aria-label={ariaLabel}
      aria-hidden={ariaLabel ? undefined : true}
      className="shrink-0 overflow-visible"
    >
      <polyline
        fill="none"
        stroke={stroke}
        strokeWidth="1.5"
        strokeLinecap="round"
        strokeLinejoin="round"
        points={points}
      />
    </svg>
  );
}
