import { useEffect, useRef, useState, type KeyboardEvent, type PointerEvent } from "react";
import { motionDefaults } from "../motion";

export interface HoldToConfirmProps {
  label: string;
  pendingLabel?: string;
  durationMs?: number;
  disabled?: boolean;
  disabledReason?: string;
  isPending?: boolean;
  variant?: "danger" | "primary";
  onConfirm: () => void;
}

export function HoldToConfirm({
  label,
  pendingLabel = "Working...",
  durationMs = motionDefaults.holdConfirmMs,
  disabled = false,
  disabledReason,
  isPending = false,
  variant = "danger",
  onConfirm,
}: HoldToConfirmProps) {
  const [progress, setProgress] = useState(0);
  const holding = useRef(false);
  const startedAt = useRef(0);
  const timer = useRef<number | null>(null);
  const fired = useRef(false);
  const blocked = disabled || isPending;

  const clearTimer = () => {
    if (timer.current !== null) {
      window.clearInterval(timer.current);
      timer.current = null;
    }
  };

  const cancel = () => {
    holding.current = false;
    clearTimer();
    if (!fired.current) setProgress(0);
  };

  const tick = () => {
    if (!holding.current) return;
    const next = Math.min(1, (Date.now() - startedAt.current) / Math.max(durationMs, 1));
    setProgress(next);
    if (next >= 1) {
      holding.current = false;
      clearTimer();
      if (!fired.current) {
        fired.current = true;
        onConfirm();
      }
    }
  };

  const begin = () => {
    if (blocked || holding.current) return;
    fired.current = false;
    holding.current = true;
    startedAt.current = Date.now();
    setProgress(0);
    tick();
    timer.current = window.setInterval(tick, 16);
  };

  useEffect(() => () => clearTimer(), []);

  const onPointerDown = (event: PointerEvent<HTMLButtonElement>) => {
    event.preventDefault();
    begin();
  };

  const onKeyDown = (event: KeyboardEvent<HTMLButtonElement>) => {
    if (event.key === " " || event.key === "Enter") {
      event.preventDefault();
      if (!event.repeat) begin();
    }
  };

  const onKeyUp = (event: KeyboardEvent<HTMLButtonElement>) => {
    if (event.key === " " || event.key === "Enter") {
      event.preventDefault();
      cancel();
    }
  };

  const tone =
    variant === "danger" ? "bg-danger-surface text-accent-fg" : "bg-accent text-accent-fg";

  return (
    <div className="inline-flex flex-col items-start gap-1">
      <button
        type="button"
        aria-disabled={blocked || undefined}
        aria-busy={isPending || undefined}
        title={disabled && disabledReason ? disabledReason : `Hold to ${label}`}
        onPointerDown={onPointerDown}
        onPointerUp={cancel}
        onPointerLeave={cancel}
        onPointerCancel={cancel}
        onKeyDown={onKeyDown}
        onKeyUp={onKeyUp}
        className={`relative inline-flex min-h-[40px] min-w-[8rem] items-center justify-center overflow-hidden rounded-control border border-transparent px-3.5 py-1.5 text-control font-medium ${tone} ${
          blocked ? "cursor-not-allowed opacity-55" : "cursor-pointer"
        }`}
      >
        <span
          aria-hidden="true"
          className="absolute inset-y-0 left-0 w-full origin-left bg-white/25"
          style={{ transform: `scaleX(${isPending ? 1 : progress})` }}
        />
        <span className="relative">{isPending ? pendingLabel : label}</span>
      </button>
      {!isPending && (
        <p className="text-label text-text-muted">Hold to confirm. Release early to cancel.</p>
      )}
      {disabled && disabledReason && <p className="text-label text-text-muted">{disabledReason}</p>}
    </div>
  );
}
