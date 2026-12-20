export interface MotionTokens {
  fastMs: number;
  baseMs: number;
  slowMs: number;
  holdConfirmMs: number;
  recentEtfLimit: number;
}

export const motionDefaults: MotionTokens = {
  fastMs: 150,
  baseMs: 220,
  slowMs: 340,
  holdConfirmMs: 900,
  recentEtfLimit: 6,
};

export const motionEaseEnter = "cubic-bezier(0.32, 0.72, 0, 1)";
export const motionEaseMove = "cubic-bezier(0.77, 0, 0.175, 1)";

export function prefersReducedMotion(): boolean {
  if (typeof window === "undefined" || typeof window.matchMedia !== "function") {
    return false;
  }
  return window.matchMedia("(prefers-reduced-motion: reduce)").matches;
}

export function resolveMotionTokens(ui: Record<string, unknown> | undefined): MotionTokens {
  const read = (key: string, fallback: number) => {
    const value = ui?.[key];
    return typeof value === "number" && Number.isFinite(value) ? value : fallback;
  };
  return {
    fastMs: read("motion_fast_ms", motionDefaults.fastMs),
    baseMs: read("motion_base_ms", motionDefaults.baseMs),
    slowMs: read("motion_slow_ms", motionDefaults.slowMs),
    holdConfirmMs: read("hold_confirm_ms", motionDefaults.holdConfirmMs),
    recentEtfLimit: read("recent_etf_limit", motionDefaults.recentEtfLimit),
  };
}
