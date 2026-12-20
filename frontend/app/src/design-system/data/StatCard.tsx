import { formatSignedDelta } from "../../lib/format";
import { Sparkline } from "../charts/Sparkline";
import { OdometerNumber } from "../primitives/OdometerNumber";

export interface StatCardProps {
  label: string;
  value: string;
  /** Optional signed percent delta (e.g., "14.82" or "-0.30"); rendered with arrow + colour. */
  delta?: string | number | null;
  subtitle?: string;
  sparkline?: readonly number[];
  hero?: boolean;
  isLoading?: boolean;
}

export function StatCard({
  label,
  value,
  delta,
  subtitle,
  sparkline,
  hero = false,
  isLoading = false,
}: StatCardProps) {
  if (isLoading) {
    return (
      <div
        role="status"
        aria-busy="true"
        aria-label={`Loading ${label}`}
        className="rounded-panel border border-border bg-panel p-4"
      >
        <div className="h-3 w-24 animate-pulse rounded-control bg-raised" />
        <div className="mt-3 h-7 w-32 animate-pulse rounded-control bg-raised" />
        <div className="mt-2 h-3 w-16 animate-pulse rounded-control bg-raised" />
      </div>
    );
  }

  const parsedDelta = delta !== undefined && delta !== null ? formatSignedDelta(delta) : null;
  const deltaClass =
    parsedDelta?.direction === "up"
      ? "text-up"
      : parsedDelta?.direction === "down"
        ? "text-down"
        : "text-text-muted";

  return (
    <article className="flex flex-col justify-between rounded-panel border border-border bg-panel p-4">
      <p className="text-label uppercase tracking-wide text-text-muted">{label}</p>
      <div className="mt-1.5 flex items-end justify-between gap-2">
        <div className="min-w-0">
          <p
            className={`truncate font-bold text-text-heading ${
              hero ? "font-display text-hero" : "text-page"
            }`}
          >
            <OdometerNumber value={value} />
          </p>
          {parsedDelta && (
            <p className={`tabular-nums-mono relative mt-1 text-table font-medium ${deltaClass}`}>
              <span aria-hidden="true">{parsedDelta.text}</span>
              <span className="sr-only">{parsedDelta.ariaLabel}</span>
            </p>
          )}
          {subtitle && <p className="mt-1 text-label text-text-muted">{subtitle}</p>}
        </div>
        {sparkline && sparkline.length >= 2 && <Sparkline data={sparkline} />}
      </div>
    </article>
  );
}
