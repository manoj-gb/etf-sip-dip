import { useTheme } from "../ThemeProvider";
import { colorTokens } from "../tokens";

export interface GaugeProps {
  label: string;
  value: number;
  min?: number;
  max?: number;
  warnThreshold?: number;
  dangerThreshold?: number;
  unit?: string;
}

export function Gauge({
  label,
  value,
  min = 0,
  max = 100,
  warnThreshold = 70,
  dangerThreshold = 85,
  unit = "%",
}: GaugeProps) {
  const { resolvedTheme } = useTheme();
  const clamped = Math.min(Math.max(value, min), max);
  const ratio = max > min ? (clamped - min) / (max - min) : 0;

  const radius = 52;
  const circumference = Math.PI * radius;
  const dashOffset = circumference * (1 - ratio);

  const toneColor =
    clamped >= dangerThreshold
      ? colorTokens.down[resolvedTheme]
      : clamped >= warnThreshold
        ? colorTokens.warn[resolvedTheme]
        : colorTokens.up[resolvedTheme];

  const statusText =
    clamped >= dangerThreshold ? "High" : clamped >= warnThreshold ? "Caution" : "Healthy";

  return (
    <div
      role="meter"
      aria-label={label}
      aria-valuemin={min}
      aria-valuemax={max}
      aria-valuenow={clamped}
      aria-valuetext={`${clamped}${unit} (${statusText})`}
      className="flex flex-col items-center rounded-panel border border-border bg-panel p-4"
    >
      <p className="text-label uppercase tracking-wide text-text-muted">{label}</p>
      <svg width="140" height="80" viewBox="0 0 140 80" className="mt-2" aria-hidden="true">
        <path
          d="M 18 68 A 52 52 0 0 1 122 68"
          fill="none"
          stroke={colorTokens.borderDefault[resolvedTheme]}
          strokeWidth="10"
          strokeLinecap="round"
        />
        <path
          d="M 18 68 A 52 52 0 0 1 122 68"
          fill="none"
          stroke={toneColor}
          strokeWidth="10"
          strokeLinecap="round"
          strokeDasharray={circumference}
          strokeDashoffset={dashOffset}
        />
      </svg>
      <p className="tabular-nums-mono -mt-4 text-page font-bold text-text-heading">
        {clamped}
        {unit}
      </p>
      <p className="mt-0.5 text-label text-text-muted">Status: {statusText}</p>
    </div>
  );
}
