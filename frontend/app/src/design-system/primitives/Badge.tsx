import type { ReactNode } from "react";

export type BadgeTone = "neutral" | "up" | "down" | "warn" | "info" | "accent";

export interface BadgeProps {
  tone?: BadgeTone;
  children: ReactNode;
  className?: string;
}

const TONE_CLASS: Record<BadgeTone, string> = {
  neutral: "border-border bg-raised text-text-primary",
  up: "border-up/50 bg-raised text-up",
  down: "border-down/50 bg-raised text-down",
  warn: "border-warn/50 bg-raised text-warn",
  info: "border-info/50 bg-raised text-info",
  accent: "border-accent/50 bg-raised text-accent-text",
};

export function Badge({ tone = "neutral", children, className = "" }: BadgeProps) {
  return (
    <span
      className={`inline-flex items-center gap-1 rounded-control border px-2 py-0.5 text-label font-semibold ${TONE_CLASS[tone]} ${className}`}
    >
      {children}
    </span>
  );
}
