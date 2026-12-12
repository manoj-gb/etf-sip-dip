import { colorTokens, type ColorTokenName, type ResolvedTheme } from "./tokens";

const SWATCH_ORDER: readonly { key: ColorTokenName; label: string; usage: string }[] = [
  { key: "bgApp", label: "bg.app", usage: "Page canvas" },
  { key: "bgPanel", label: "bg.panel", usage: "Cards & panels" },
  { key: "bgRaised", label: "bg.raised", usage: "Hover & inputs" },
  { key: "borderDefault", label: "border.default", usage: "Panel dividers" },
  { key: "textHeading", label: "text.heading", usage: "Headings & hero" },
  { key: "textPrimary", label: "text.primary", usage: "Body copy" },
  { key: "textMuted", label: "text.muted", usage: "Labels & axes" },
  { key: "up", label: "up", usage: "Gain / buy" },
  { key: "down", label: "down", usage: "Loss / error" },
  { key: "accent", label: "accent", usage: "Primary action" },
  { key: "accentText", label: "accent.text", usage: "Links on surface" },
  { key: "brand", label: "brand", usage: "Brand positive" },
  { key: "warn", label: "warn", usage: "Shadow / warning" },
  { key: "info", label: "info", usage: "Neutral info" },
];

export function TokenSwatchGrid({ theme }: { theme: ResolvedTheme }) {
  return (
    <section aria-labelledby="swatches-heading" className="space-y-3">
      <h2 id="swatches-heading" className="text-section font-semibold text-text-heading">
        Semantic Colour Tokens ({theme})
      </h2>
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-4 lg:grid-cols-7">
        {SWATCH_ORDER.map(({ key, label, usage }) => {
          const hex = colorTokens[key][theme];
          return (
            <div key={key} className="rounded-panel border border-border bg-panel p-3">
              <div
                className="h-9 w-full rounded-control border border-border"
                style={{ backgroundColor: hex }}
                aria-hidden="true"
              />
              <p className="mt-2 text-table font-medium text-text-heading">{label}</p>
              <p className="tabular-nums-mono text-label text-text-muted">{hex}</p>
              <p className="text-label text-text-muted">{usage}</p>
            </div>
          );
        })}
      </div>
    </section>
  );
}
