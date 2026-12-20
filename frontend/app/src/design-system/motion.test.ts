import { describe, expect, it } from "vitest";
import { motionDefaults, resolveMotionTokens } from "./motion";

describe("motion tokens", () => {
  it("uses documented defaults when config is missing", () => {
    expect(resolveMotionTokens(undefined)).toEqual(motionDefaults);
  });

  it("overrides defaults from ui config numbers", () => {
    expect(
      resolveMotionTokens({
        motion_fast_ms: 120,
        hold_confirm_ms: 700,
        recent_etf_limit: 4,
      }),
    ).toMatchObject({
      fastMs: 120,
      holdConfirmMs: 700,
      recentEtfLimit: 4,
      baseMs: motionDefaults.baseMs,
    });
  });
});
