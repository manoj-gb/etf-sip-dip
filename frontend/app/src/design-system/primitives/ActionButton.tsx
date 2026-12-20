import { Loader2, RefreshCw } from "lucide-react";
import type { KeyboardEvent, MouseEvent } from "react";
import type { ApiError } from "../../api/client";

export type ActionButtonVariant = "primary" | "secondary" | "danger" | "ghost";

export interface ActionButtonProps {
  label: string;
  pendingLabel?: string;
  isPending: boolean;
  isSlow?: boolean;
  disabled?: boolean;
  disabledReason?: string;
  variant?: ActionButtonVariant;
  error?: ApiError | null;
  onAction: () => void;
  onRetry?: () => void;
  className?: string;
}

const VARIANT_CLASSES: Record<ActionButtonVariant, string> = {
  primary: "bg-accent text-accent-fg border-transparent hover:bg-accent-surface-hover",
  secondary:
    "bg-raised text-text-primary border-border hover:border-border-strong hover:text-text-heading",
  danger: "bg-danger-surface text-accent-fg border-transparent hover:opacity-90",
  ghost: "bg-transparent text-text-primary border-transparent hover:bg-raised",
};

/**
 * Single-flight async action button.
 * Uses aria-busy + aria-disabled instead of native disabled so keyboard focus is preserved
 * during submission, locks layout width via CSS grid overlay, and renders inline error + retry.
 */
export function ActionButton({
  label,
  pendingLabel = "Working...",
  isPending,
  isSlow = false,
  disabled = false,
  disabledReason,
  variant = "primary",
  error = null,
  onAction,
  onRetry,
  className = "",
}: ActionButtonProps) {
  const blocked = isPending || disabled;

  const handleClick = (event: MouseEvent<HTMLButtonElement>) => {
    if (blocked) {
      event.preventDefault();
      event.stopPropagation();
      return;
    }
    onAction();
  };

  const handleKeyDown = (event: KeyboardEvent<HTMLButtonElement>) => {
    if (blocked && (event.key === "Enter" || event.key === " ")) {
      event.preventDefault();
      event.stopPropagation();
    }
  };

  return (
    <div className="inline-flex flex-col items-start gap-1.5">
      <button
        type="button"
        aria-busy={isPending || undefined}
        aria-disabled={blocked || undefined}
        title={disabled && disabledReason ? disabledReason : undefined}
        onClick={handleClick}
        onKeyDown={handleKeyDown}
        className={`relative inline-grid min-h-[40px] place-items-center overflow-hidden rounded-control border px-3.5 py-1.5 text-control font-medium transition-[color,background-color,opacity] duration-[var(--motion-fast,150ms)] ${VARIANT_CLASSES[variant]} ${
          blocked ? "cursor-not-allowed" : "cursor-pointer"
        } ${className}`}
      >
        <span
          aria-hidden="true"
          className="absolute inset-y-0 left-0 w-full origin-left bg-white/20 transition-transform duration-[var(--motion-base,220ms)]"
          style={{ transform: `scaleX(${isPending ? 1 : 0})` }}
        />
        {/* Width-locking layer keeps button width identical across idle and pending states */}
        <span
          aria-hidden={isPending}
          className={`relative col-start-1 row-start-1 ${isPending ? "invisible" : "visible"}`}
        >
          {label}
        </span>
        <span
          aria-hidden={!isPending}
          className={`relative col-start-1 row-start-1 inline-flex items-center gap-2 whitespace-nowrap ${
            isPending ? "visible" : "invisible"
          }`}
        >
          <Loader2 className="h-3.5 w-3.5 animate-spin" aria-hidden="true" />
          <span>{pendingLabel}</span>
        </span>
      </button>

      {isPending && isSlow && (
        <p role="status" className="text-label text-warn">
          Taking longer than usual... still waiting for server confirmation.
        </p>
      )}

      {!isPending && disabled && disabledReason && (
        <p className="text-label text-text-muted">{disabledReason}</p>
      )}

      {!isPending && error && (
        <div
          role="alert"
          className="flex flex-wrap items-center gap-2 rounded-control border border-down bg-raised px-2.5 py-1.5 text-label"
        >
          <span className="font-medium text-down">{error.message}</span>
          {error.correlationId && (
            <span className="tabular-nums-mono text-text-muted">Ref: {error.correlationId}</span>
          )}
          {onRetry && (
            <button
              type="button"
              onClick={onRetry}
              className="inline-flex items-center gap-1 rounded-control border border-border bg-panel px-2 py-0.5 font-medium text-text-heading hover:bg-raised"
            >
              <RefreshCw className="h-3 w-3" aria-hidden="true" />
              Retry
            </button>
          )}
        </div>
      )}
    </div>
  );
}
