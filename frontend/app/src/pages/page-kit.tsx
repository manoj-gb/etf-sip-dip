import type { ReactNode } from "react";
import { ApiError } from "../api/client";
import { ErrorState, Skeleton } from "../design-system";
import { formatInr, formatPercent } from "../lib/format";

export interface MetricValue {
  value?: number | string | null;
  unit?: string;
  as_of?: string;
  source?: string;
  reason?: string | null;
}

export function decimalString(value: unknown): string | null {
  if (value === null || value === undefined) return null;
  if (typeof value === "number") {
    if (!Number.isFinite(value)) return null;
    return String(value);
  }
  if (typeof value === "string") {
    const trimmed = value.trim();
    return trimmed === "" ? null : trimmed;
  }
  return null;
}

export function moneyText(value: unknown): string {
  return formatInr(decimalString(value));
}

export function percentText(
  value: unknown,
  options: { showSign?: boolean; decimals?: number } = {},
): string {
  return formatPercent(decimalString(value), {
    showSign: options.showSign ?? false,
    decimals: options.decimals ?? 2,
  });
}

/** API rate as a fraction (0.18) shown as a percent. */
export function rateText(value: unknown): string {
  const raw = decimalString(value);
  if (raw === null) return "n/a";
  const asNumber = Number(raw);
  if (!Number.isFinite(asNumber)) return "n/a";
  return formatPercent((asNumber * 100).toFixed(4));
}

export function metricText(metric: MetricValue | undefined, fallbackUnit?: string): string {
  if (!metric || metric.value === null || metric.value === undefined) {
    return metric?.reason ? "n/a" : "n/a";
  }
  const unit = fallbackUnit ?? metric.unit ?? "pct";
  if (unit === "inr") return moneyText(metric.value);
  if (unit === "pct") return percentText(metric.value, { showSign: true });
  const raw = decimalString(metric.value);
  if (raw === null) return "n/a";
  const asNumber = Number(raw);
  return Number.isFinite(asNumber) ? asNumber.toFixed(2) : raw;
}

export function errorMessage(error: unknown): string {
  if (error instanceof ApiError) return error.message;
  if (error instanceof Error) return error.message;
  return "Could not load this page.";
}

export function errorCorrelation(error: unknown): string | null {
  return error instanceof ApiError ? error.correlationId : null;
}

export function QueryGate({
  isPending,
  error,
  onRetry,
  pendingLabel = "Loading",
  children,
}: {
  isPending: boolean;
  error: unknown;
  onRetry?: () => void;
  pendingLabel?: string;
  children: ReactNode;
}) {
  if (isPending) return <Skeleton lines={8} label={pendingLabel} />;
  if (error) {
    return (
      <ErrorState
        message={errorMessage(error)}
        correlationId={errorCorrelation(error)}
        onRetry={onRetry}
      />
    );
  }
  return <div className="content-handoff">{children}</div>;
}

export function PageHeader({
  title,
  description,
  actions,
}: {
  title: string;
  description?: string;
  actions?: ReactNode;
}) {
  return (
    <header className="flex flex-wrap items-end justify-between gap-4">
      <div>
        <h1 className="font-display text-page font-bold text-text-heading">{title}</h1>
        {description && <p className="mt-1 text-body text-text-muted">{description}</p>}
      </div>
      {actions}
    </header>
  );
}

export function triggerDownload(filename: string, contents: string, type: string) {
  const blob = new Blob([contents], { type });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  link.click();
  URL.revokeObjectURL(url);
}
