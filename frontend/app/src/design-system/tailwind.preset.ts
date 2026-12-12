import type { Config } from "tailwindcss";
import { tokens } from "./tokens";

export const designSystemPreset: Partial<Config> = {
  theme: {
    extend: {
      colors: {
        app: "var(--color-bg-app)",
        panel: "var(--color-bg-panel)",
        raised: "var(--color-bg-raised)",
        border: {
          DEFAULT: "var(--color-border-default)",
          strong: "var(--color-border-strong)",
        },
        text: {
          primary: "var(--color-text-primary)",
          heading: "var(--color-text-heading)",
          muted: "var(--color-text-muted)",
        },
        up: "var(--color-up)",
        down: "var(--color-down)",
        "danger-surface": "var(--color-danger-surface)",
        accent: {
          DEFAULT: "var(--color-accent)",
          hover: "var(--color-accent-hover)",
          "surface-hover": "var(--color-accent-surface-hover)",
          text: "var(--color-accent-text)",
          fg: "var(--color-accent-fg)",
        },
        brand: "var(--color-brand)",
        warn: "var(--color-warn)",
        info: "var(--color-info)",
        "chart-grid": "var(--color-chart-grid)",
      },
      fontFamily: {
        ui: [tokens.font.ui],
        display: [tokens.font.display],
        mono: [tokens.font.mono],
      },
      fontSize: {
        label: [`${tokens.typeScale.label}px`, { lineHeight: "1.35" }],
        table: [`${tokens.typeScale.table}px`, { lineHeight: "1.35" }],
        body: [`${tokens.typeScale.body}px`, { lineHeight: "1.45" }],
        control: [`${tokens.typeScale.control}px`, { lineHeight: "1.35" }],
        section: [`${tokens.typeScale.section}px`, { lineHeight: "1.35" }],
        page: [`${tokens.typeScale.page}px`, { lineHeight: "1.25" }],
        hero: [`${tokens.typeScale.hero}px`, { lineHeight: "1.15" }],
      },
      borderRadius: {
        control: `${tokens.radius.control}px`,
        panel: `${tokens.radius.panel}px`,
      },
      maxWidth: {
        content: `${tokens.layout.contentMaxWidth}px`,
      },
      spacing: {
        rail: `${tokens.layout.railCollapsed}px`,
        "rail-expanded": `${tokens.layout.railExpanded}px`,
        topbar: `${tokens.layout.topBar}px`,
      },
    },
  },
};
