import { AlertCircle, Inbox, RefreshCw } from "lucide-react";
import type { ReactNode } from "react";
import { Button } from "./Button";

export interface SkeletonProps {
  lines?: number;
  label?: string;
  className?: string;
}

export function Skeleton({ lines = 3, label = "Loading content", className = "" }: SkeletonProps) {
  return (
    <div role="status" aria-busy="true" aria-label={label} className={`space-y-2 ${className}`}>
      {Array.from({ length: lines }).map((_, idx) => (
        <div
          key={idx}
          className="skeleton-shimmer h-8 rounded-control bg-raised"
          style={{ width: idx === lines - 1 && lines > 1 ? "72%" : "100%" }}
        />
      ))}
    </div>
  );
}

export interface EmptyStateProps {
  title: string;
  description: string;
  icon?: ReactNode;
  actionLabel?: string;
  onAction?: () => void;
}

export function EmptyState({ title, description, icon, actionLabel, onAction }: EmptyStateProps) {
  return (
    <div role="status" className="flex flex-col items-center justify-center px-6 py-10 text-center">
      <div className="rounded-panel border border-border bg-raised p-2.5 text-text-muted">
        {icon ?? <Inbox className="h-5 w-5" aria-hidden="true" />}
      </div>
      <h3 className="mt-3 text-body font-semibold text-text-heading">{title}</h3>
      <p className="mt-1 max-w-sm text-table text-text-muted">{description}</p>
      {actionLabel && onAction && (
        <Button variant="primary" size="sm" className="mt-4" onClick={onAction}>
          {actionLabel}
        </Button>
      )}
    </div>
  );
}

export interface ErrorStateProps {
  message: string;
  correlationId?: string | null;
  onRetry?: () => void;
}

export function ErrorState({ message, correlationId, onRetry }: ErrorStateProps) {
  return (
    <div role="alert" className="flex flex-col items-center justify-center px-6 py-10 text-center">
      <div className="rounded-panel border border-down/50 bg-raised p-2.5 text-down">
        <AlertCircle className="h-5 w-5" aria-hidden="true" />
      </div>
      <p className="mt-3 text-body font-semibold text-down">{message}</p>
      {correlationId && (
        <p className="tabular-nums-mono mt-1 text-label text-text-muted">
          Correlation ID: {correlationId}
        </p>
      )}
      {onRetry && (
        <Button variant="secondary" size="sm" className="mt-4" onClick={onRetry}>
          <RefreshCw className="h-3.5 w-3.5" aria-hidden="true" />
          Retry
        </Button>
      )}
    </div>
  );
}
