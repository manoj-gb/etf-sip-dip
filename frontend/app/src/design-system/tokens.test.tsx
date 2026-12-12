import { describe, expect, it } from "vitest";
import {
  colorTokens,
  getChartTheme,
  tokens,
  type ColorTokenName,
  type ResolvedTheme,
} from "./tokens";

function hexToRgb(hex: string): [number, number, number] {
  const clean = hex.replace("#", "");
  if (clean.length !== 6) {
    throw new Error(`Expected 6-digit hex color, got: ${hex}`);
  }
  return [
    parseInt(clean.slice(0, 2), 16),
    parseInt(clean.slice(2, 4), 16),
    parseInt(clean.slice(4, 6), 16),
  ];
}

function relativeLuminance(hex: string): number {
  const [r, g, b] = hexToRgb(hex).map((c) => {
    const s = c / 255;
    return s <= 0.03928 ? s / 12.92 : Math.pow((s + 0.055) / 1.055, 2.4);
  });
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}

function contrastRatio(fgHex: string, bgHex: string): number {
  const l1 = relativeLuminance(fgHex);
  const l2 = relativeLuminance(bgHex);
  const lighter = Math.max(l1, l2);
  const darker = Math.min(l1, l2);
  return (lighter + 0.05) / (darker + 0.05);
}

describe("design tokens", () => {
  it("preserves exact dark palette hex values from design.md section 1", () => {
    expect(colorTokens.bgApp.dark).toBe("#050508");
    expect(colorTokens.bgPanel.dark).toBe("#000000");
    expect(colorTokens.bgRaised.dark).toBe("#0d0e14");
    expect(colorTokens.borderDefault.dark).toBe("#363a45");
    expect(colorTokens.textPrimary.dark).toBe("#e4e4e7");
    expect(colorTokens.textHeading.dark).toBe("#fafafa");
    expect(colorTokens.textMuted.dark).toBe("#787b86");
    expect(colorTokens.up.dark).toBe("#089981");
    expect(colorTokens.down.dark).toBe("#f23645");
    expect(colorTokens.accent.dark).toBe("#2962ff");
    expect(colorTokens.accentHover.dark).toBe("#448aff");
    expect(colorTokens.brand.dark).toBe("#10b981");
    expect(colorTokens.warn.dark).toBe("#f59e0b");
    expect(colorTokens.info.dark).toBe("#38bdf8");
  });

  it("defines typography, spacing, radius, and density scales from design.md", () => {
    expect(tokens.font.ui).toContain("DM Sans");
    expect(tokens.font.display).toContain("Syne");
    expect(tokens.font.mono).toContain("JetBrains Mono");
    expect(tokens.space).toEqual([4, 8, 12, 16, 24, 32]);
    expect(tokens.radius).toEqual({ control: 4, panel: 8 });
    expect(tokens.density).toEqual({ compact: 32, comfortable: 40 });
    expect(tokens.typeScale).toEqual({
      label: 11,
      table: 12,
      body: 13,
      control: 14,
      section: 16,
      page: 20,
      hero: 28,
    });
  });

  const themes: ResolvedTheme[] = ["dark", "light"];
  const textTokens: ColorTokenName[] = [
    "textPrimary",
    "textHeading",
    "textMuted",
    "up",
    "down",
    "accentText",
    "accentHover",
    "brand",
    "warn",
    "info",
  ];
  const surfaces: ColorTokenName[] = ["bgApp", "bgPanel", "bgRaised"];

  for (const theme of themes) {
    it(`meets WCAG 2.1 AA (>= 4.5:1) for all semantic text tokens on every surface in ${theme} theme`, () => {
      for (const fg of textTokens) {
        for (const bg of surfaces) {
          const ratio = contrastRatio(colorTokens[fg][theme], colorTokens[bg][theme]);
          expect(
            ratio,
            `${theme}: ${fg} (${colorTokens[fg][theme]}) on ${bg} (${colorTokens[bg][theme]}) was ${ratio.toFixed(2)}:1`,
          ).toBeGreaterThanOrEqual(4.5);
        }
      }
    });

    it(`meets >= 12:1 contrast for primary text on panel in ${theme} theme`, () => {
      const ratio = contrastRatio(colorTokens.textPrimary[theme], colorTokens.bgPanel[theme]);
      expect(ratio).toBeGreaterThanOrEqual(12);
    });

    it(`meets >= 4.5:1 contrast for accent and danger button foregrounds in ${theme} theme`, () => {
      const baseRatio = contrastRatio(
        colorTokens.accentForeground[theme],
        colorTokens.accent[theme],
      );
      const hoverRatio = contrastRatio(
        colorTokens.accentForeground[theme],
        colorTokens.accentSurfaceHover[theme],
      );
      const dangerRatio = contrastRatio(
        colorTokens.accentForeground[theme],
        colorTokens.dangerSurface[theme],
      );
      expect(baseRatio).toBeGreaterThanOrEqual(4.5);
      expect(hoverRatio).toBeGreaterThanOrEqual(4.5);
      expect(dangerRatio).toBeGreaterThanOrEqual(4.5);
    });

    it(`derives chart theme for ${theme} from the single token source`, () => {
      const chart = getChartTheme(theme);
      expect(chart.up).toBe(colorTokens.up[theme]);
      expect(chart.down).toBe(colorTokens.down[theme]);
      expect(chart.background).toBe(colorTokens.bgPanel[theme]);
      expect(chart.text).toBe(colorTokens.textMuted[theme]);
      expect(chart.sma).toHaveLength(3);
    });
  }
});
