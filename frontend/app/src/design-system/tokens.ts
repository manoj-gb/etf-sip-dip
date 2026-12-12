export type ResolvedTheme = "dark" | "light";
export type ThemePreference = ResolvedTheme | "system";
export type Density = "compact" | "comfortable";

export interface ThemeColorPair {
  readonly dark: string;
  readonly light: string;
}

/**
 * Single source of truth for all colour tokens across dark (default, priority) and light themes.
 * Dark values match specs/006-ui-design-system/design.md section 1 verbatim.
 * Every text/surface pair is verified >= 4.5:1 WCAG 2.1 AA by tokens.test.tsx.
 */
export const colorTokens = {
  // Surfaces
  bgApp: { dark: "#050508", light: "#f3f4f6" },
  bgPanel: { dark: "#000000", light: "#ffffff" },
  bgRaised: { dark: "#0d0e14", light: "#eef1f5" },

  // Borders
  borderDefault: { dark: "#363a45", light: "#cbd2dc" },
  borderStrong: { dark: "rgba(255, 255, 255, 0.2)", light: "rgba(15, 23, 42, 0.28)" },

  // Text
  textPrimary: { dark: "#e4e4e7", light: "#18181b" },
  textHeading: { dark: "#fafafa", light: "#09090b" },
  textMuted: { dark: "#787b86", light: "#525866" },

  // Semantic market / status signals (always paired with +/- sign, arrows, or labels)
  up: { dark: "#089981", light: "#05705c" },
  down: { dark: "#f23645", light: "#c81e2b" },
  /** High-contrast red surface for solid white-text danger buttons (>= 4.5:1 WCAG AA). */
  dangerSurface: { dark: "#c81e2b", light: "#c81e2b" },
  accent: { dark: "#2962ff", light: "#1d4ed8" },
  accentHover: { dark: "#448aff", light: "#1e40af" },
  accentSurfaceHover: { dark: "#1f51e0", light: "#1e40af" },
  accentText: { dark: "#448aff", light: "#1d4ed8" },
  accentForeground: { dark: "#ffffff", light: "#ffffff" },
  brand: { dark: "#10b981", light: "#047857" },
  warn: { dark: "#f59e0b", light: "#a14908" },
  info: { dark: "#38bdf8", light: "#0369a1" },

  // Chart structural tokens
  chartGrid: { dark: "#1c1f2a", light: "#e2e8f0" },
} as const satisfies Record<string, ThemeColorPair>;

export type ColorTokenName = keyof typeof colorTokens;

export const chartSmaTokens = {
  dark: ["#2962ff", "#f59e0b", "#a78bfa"] as const,
  light: ["#1d4ed8", "#b45309", "#6d28d9"] as const,
} as const;

export const tokens = {
  color: colorTokens,
  font: {
    ui: '"DM Sans", system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif',
    /** Display headings only: page title (20px) and hero metric (28px). */
    display: '"Syne", "DM Sans", system-ui, sans-serif',
    /** All numeric values and code; pair with font-variant-numeric: tabular-nums. */
    mono: '"JetBrains Mono", ui-monospace, SFMono-Regular, Menlo, Consolas, monospace',
  },
  typeScale: {
    label: 11,
    table: 12,
    body: 13,
    control: 14,
    section: 16,
    page: 20,
    hero: 28,
  },
  space: [4, 8, 12, 16, 24, 32] as const,
  radius: {
    control: 4,
    panel: 8,
  },
  density: {
    compact: 32,
    comfortable: 40,
  },
  layout: {
    railCollapsed: 56,
    railExpanded: 220,
    topBar: 48,
    contentMaxWidth: 1600,
    breakpoints: {
      sm: 640,
      lg: 1024,
      xl: 1440,
    },
  },
} as const;

export interface ChartTheme {
  background: string;
  surface: string;
  grid: string;
  border: string;
  text: string;
  heading: string;
  up: string;
  down: string;
  accent: string;
  sma: readonly [string, string, string];
  fontFamily: string;
  monoFontFamily: string;
}

export function getChartTheme(theme: ResolvedTheme): ChartTheme {
  return {
    background: colorTokens.bgPanel[theme],
    surface: colorTokens.bgRaised[theme],
    grid: colorTokens.chartGrid[theme],
    border: colorTokens.borderDefault[theme],
    text: colorTokens.textMuted[theme],
    heading: colorTokens.textHeading[theme],
    up: colorTokens.up[theme],
    down: colorTokens.down[theme],
    accent: colorTokens.accent[theme],
    sma: chartSmaTokens[theme],
    fontFamily: tokens.font.ui,
    monoFontFamily: tokens.font.mono,
  };
}
