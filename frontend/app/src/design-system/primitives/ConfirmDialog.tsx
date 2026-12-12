import { AlertTriangle } from "lucide-react";
import { useState, type ReactNode } from "react";
import type { ApiError } from "../../api/client";
import { ActionButton } from "./ActionButton";
import { Button } from "./Button";
import { Input } from "./Input";
import { Modal } from "./Modal";

export interface ConfirmDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  title: string;
  description: string;
  /** Optional body explaining impact, checklist items, or diff summary. */
  children?: ReactNode;
  /**
   * When set (e.g. "ENABLE LIVE"), the user must type this exact phrase before
   * the confirm button becomes enabled.
   */
  requiredPhrase?: string;
  confirmLabel?: string;
  pendingLabel?: string;
  cancelLabel?: string;
  tone?: "danger" | "warn";
  isPending?: boolean;
  isSlow?: boolean;
  error?: ApiError | null;
  onConfirm: () => void;
  onRetry?: () => void;
}

/**
 * Explicit confirmation dialog for risky/irreversible actions (FR-004 / US4):
 * - Kill-switch release
 * - Config rollback
 * - Live-mode enable (with requiredPhrase typed confirmation)
 *
 * Uses ActionButton for single-flight submission and clears typed confirmation on close.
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
  onConfirm,
  onRetry,
}: ConfirmDialogProps) {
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
          <ActionButton
            label={confirmLabel}
            pendingLabel={pendingLabel}
            variant={tone === "danger" ? "danger" : "primary"}
            isPending={isPending}
            isSlow={isSlow}
            disabled={!canConfirm}
            disabledReason={
              requiredPhrase && !phraseSatisfied
                ? `Type "${requiredPhrase}" to enable confirmation`
                : undefined
            }
            error={error}
            onAction={() => {
              if (canConfirm) {
                setTyped("");
                onConfirm();
              }
            }}
            onRetry={onRetry}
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
      </div>
    </Modal>
  );
}
