import { AlertTriangle } from "lucide-react";
import { useState, type ReactNode } from "react";
import type { ApiError } from "../../api/client";
import { useMotionTokens } from "../MotionProvider";
import { Button } from "./Button";
import { HoldToConfirm } from "./HoldToConfirm";
import { Input } from "./Input";
import { Modal } from "./Modal";

export interface ConfirmDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  title: string;
  description: string;
  children?: ReactNode;
  requiredPhrase?: string;
  confirmLabel?: string;
  pendingLabel?: string;
  cancelLabel?: string;
  tone?: "danger" | "warn";
  isPending?: boolean;
  isSlow?: boolean;
  error?: ApiError | null;
  holdDurationMs?: number;
  onConfirm: () => void;
  onRetry?: () => void;
}

/**
 * Explicit confirmation dialog for risky/irreversible actions:
 * kill-switch release, config rollback, and live-mode enable.
 * Confirm requires a hold; live mode still requires the typed phrase first.
 */
export function ConfirmDialog({
  open,
  onOpenChange,
  title,
  description,
  children,
  requiredPhrase,
  confirmLabel = "Confirm",
  pendingLabel = "Working...",
  cancelLabel = "Cancel",
  tone = "danger",
  isPending = false,
  isSlow = false,
  error = null,
  holdDurationMs,
  onConfirm,
  onRetry,
}: ConfirmDialogProps) {
  const motion = useMotionTokens();
  const [typed, setTyped] = useState("");
  const currentTyped = open ? typed : "";

  const handleOpenChange = (next: boolean) => {
    if (isPending) return;
    if (!next) setTyped("");
    onOpenChange(next);
  };

  const phraseSatisfied = !requiredPhrase || currentTyped.trim() === requiredPhrase;
  const canConfirm = phraseSatisfied && !isPending;

  return (
    <Modal
      open={open}
      onOpenChange={handleOpenChange}
      title={title}
      description={description}
      footer={
        <>
          <Button variant="secondary" disabled={isPending} onClick={() => handleOpenChange(false)}>
            {cancelLabel}
          </Button>
          <HoldToConfirm
            label={confirmLabel}
            pendingLabel={pendingLabel}
            durationMs={holdDurationMs ?? motion.holdConfirmMs}
            variant={tone === "danger" ? "danger" : "primary"}
            isPending={isPending}
            disabled={!canConfirm}
            disabledReason={
              requiredPhrase && !phraseSatisfied
                ? `Type "${requiredPhrase}" to enable confirmation`
                : undefined
            }
            onConfirm={() => {
              if (canConfirm) {
                setTyped("");
                onConfirm();
              }
            }}
          />
        </>
      }
    >
      <div className="space-y-3">
        <div
          className={`flex items-start gap-2.5 rounded-control border bg-raised p-3 text-table ${
            tone === "danger"
              ? "border-down/60 text-text-primary"
              : "border-warn/60 text-text-primary"
          }`}
        >
          <AlertTriangle
            className={`mt-0.5 h-4 w-4 shrink-0 ${tone === "danger" ? "text-down" : "text-warn"}`}
            aria-hidden="true"
          />
          <div className="min-w-0 flex-1">
            {children ?? (
              <p>This action is audited in immutable audit_events and takes effect immediately.</p>
            )}
          </div>
        </div>

        {requiredPhrase && (
          <Input
            label={`Type ${requiredPhrase} to confirm`}
            value={currentTyped}
            onChange={(e) => setTyped(e.target.value)}
            placeholder={requiredPhrase}
            autoComplete="off"
            spellCheck={false}
            helperText="Exact case-sensitive match required before proceeding."
          />
        )}

        {isPending && isSlow && (
          <p role="status" className="text-label text-warn">
            Taking longer than usual... still waiting for server confirmation.
          </p>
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
                Retry
              </button>
            )}
          </div>
        )}
      </div>
    </Modal>
  );
}
