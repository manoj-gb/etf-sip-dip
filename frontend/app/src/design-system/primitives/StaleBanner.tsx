import { AlertTriangle, RefreshCw } from "lucide-react";
import { formatIstDateTime } from "../../lib/format";

export interface StaleBannerProps {
  lastUpdatedAt: Date | null;
  message?: string;
  onRetry?: () => void;
  isRetrying?: boolean;
}

export function StaleBanner({
  lastUpdatedAt,
  message = "Data may be stale — unable to reach the API for a fresh update.",
  onRetry,
  isRetrying = false,
}: StaleBannerProps) {
  return (
    <div
      role="status"
      aria-live="polite"
      className="flex flex-wrap items-center justify-between gap-2 border-b border-warn bg-raised px-4 py-2 text-table"
    >
      <div className="flex items-center gap-2">
        <AlertTriangle className="h-4 w-4 shrink-0 text-warn" aria-hidden="true" />
        <span className="font-medium text-text-heading">{message}</span>
        <span className="tabular-nums-mono text-label text-text-muted">
          {lastUpdatedAt ? `Last updated: ${formatIstDateTime(lastUpdatedAt)}` : "Never updated"}
        </span>
      </div>
      {onRetry && (
        <button
          type="button"
          onClick={onRetry}
          disabled={isRetrying}
          className="inline-flex items-center gap-1.5 rounded-control border border-border bg-panel px-2.5 py-1 text-label font-medium text-text-heading hover:bg-raised disabled:opacity-60"
        >
          <RefreshCw className={`h-3 w-3 ${isRetrying ? "animate-spin" : ""}`} aria-hidden="true" />
          {isRetrying ? "Refreshing..." : "Retry"}
        </button>
      )}
    </div>
  );
}
