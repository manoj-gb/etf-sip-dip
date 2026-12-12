import {
  formatInr,
  formatInrCompact,
  formatIstDate,
  formatIstTime,
  formatPaise,
  formatSignedDelta,
  getMarketStatus,
  type MarketStatus,
} from "../lib/format";
import { useTheme } from "./ThemeProvider";
import { TokenSwatchGrid } from "./TokenSwatchGrid";
import type { Density, ThemePreference } from "./tokens";

const THEME_OPTIONS: readonly { value: ThemePreference; label: string }[] = [
  { value: "dark", label: "Dark" },
  { value: "light", label: "Light" },
  { value: "system", label: "System" },
];

const DENSITY_OPTIONS: readonly { value: Density; label: string }[] = [
  { value: "compact", label: "Compact (32px)" },
  { value: "comfortable", label: "Comfortable (40px)" },
];

const SAMPLE_HOLDINGS = [
  { symbol: "NIFTYBEES", ltp: "275.58", value: "14000000", delta: "1.25" },
  { symbol: "MID150BEES", ltp: "238.90", value: "320000", delta: "-0.30" },
  { symbol: "SMALL250", ltp: "164.15", value: "1234567.89", delta: "0" },
];

const MARKET_STATUS_LABELS: Record<MarketStatus, string> = {
  closed: "Closed",
  open: "Open",
  decision_window: "Pre-close window",
  post_cutoff: "Post-cutoff",
};

function deltaColorClass(direction: "up" | "down" | "flat"): string {
  if (direction === "up") return "text-up";
  if (direction === "down") return "text-down";
  return "text-text-muted";
}

export function TokenPreview() {
  const { preference, resolvedTheme, setPreference, density, setDensity } = useTheme();
  const now = new Date();
  const marketStatus = getMarketStatus(now);
  const portfolioDelta = formatSignedDelta("14.82");
  const carryDelta = formatSignedDelta("-0.30");

  return (
    <div className="min-h-screen bg-app text-text-primary">
      <header className="sticky top-0 z-10 border-b border-border bg-panel">
        <div className="mx-auto flex min-h-topbar max-w-content flex-wrap items-center justify-between gap-3 px-4 py-2">
          <div className="flex items-center gap-3">
            <h1 className="font-display text-page font-bold tracking-tight text-text-heading">
              INSIDER
            </h1>
            <span className="rounded-control border border-border bg-raised px-2 py-0.5 text-label text-text-muted">
              Phase 2 · Tokens &amp; Formatting
            </span>
          </div>

          <div className="flex flex-wrap items-center gap-3">
            <div
              role="group"
              aria-label="Theme"
              className="inline-flex rounded-control border border-border bg-raised p-0.5"
            >
              {THEME_OPTIONS.map((opt) => {
                const active = preference === opt.value;
                return (
                  <button
                    key={opt.value}
                    type="button"
                    aria-pressed={active}
                    onClick={() => setPreference(opt.value)}
                    className={`rounded-control px-2.5 py-1 text-label font-medium transition-colors ${
                      active ? "bg-accent text-accent-fg" : "text-text-primary hover:bg-panel"
                    }`}
                  >
                    {opt.label}
                  </button>
                );
              })}
            </div>

            <a
              href="/"
              className="text-body font-medium text-accent-text hover:text-accent-hover hover:underline"
            >
              Back to current console
            </a>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-content space-y-6 p-4 sm:p-6">
        <section aria-labelledby="metrics-heading" className="space-y-3">
          <div className="flex flex-wrap items-baseline justify-between gap-2">
            <h2 id="metrics-heading" className="text-section font-semibold text-text-heading">
              Formatting &amp; Signal Verification
            </h2>
            <p className="tabular-nums-mono text-table text-text-muted">
              {formatIstDate(now)} · {formatIstTime(now)} · Market:{" "}
              <span className="text-text-primary">{MARKET_STATUS_LABELS[marketStatus]}</span>
            </p>
          </div>

          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <article className="rounded-panel border border-border bg-panel p-4">
              <p className="text-label uppercase tracking-wide text-text-muted">
                Portfolio (Compact Crore)
              </p>
              <p className="mt-1 font-display text-hero font-bold text-text-heading">
                {formatInrCompact("14000000")}
              </p>
              <p
                className={`tabular-nums-mono mt-1 text-table font-medium ${deltaColorClass(portfolioDelta.direction)}`}
                aria-label={portfolioDelta.ariaLabel}
              >
                {portfolioDelta.text}
              </p>
            </article>

            <article className="rounded-panel border border-border bg-panel p-4">
              <p className="text-label uppercase tracking-wide text-text-muted">
                Carry Pool (Compact Lakh)
              </p>
              <p className="mt-1 font-display text-hero font-bold text-text-heading">
                {formatInrCompact("320000")}
              </p>
              <p
                className={`tabular-nums-mono mt-1 text-table font-medium ${deltaColorClass(carryDelta.direction)}`}
                aria-label={carryDelta.ariaLabel}
              >
                {carryDelta.text}
              </p>
            </article>

            <article className="rounded-panel border border-border bg-panel p-4">
              <p className="text-label uppercase tracking-wide text-text-muted">
                Indian Grouping (Paise)
              </p>
              <p className="tabular-nums-mono mt-2 text-page font-semibold text-text-heading">
                {formatPaise(123456789n)}
              </p>
              <p className="tabular-nums-mono mt-1 text-table text-text-muted">
                Negative: {formatInrCompact("-320000")}
              </p>
            </article>

            <article className="rounded-panel border border-border bg-panel p-4">
              <p className="text-label uppercase tracking-wide text-text-muted">Active Theme</p>
              <p className="mt-2 text-page font-semibold capitalize text-text-heading">
                {resolvedTheme}
              </p>
              <p className="mt-1 text-table text-text-muted">
                Preference: <span className="capitalize text-text-primary">{preference}</span>
              </p>
            </article>
          </div>
        </section>

        <section aria-labelledby="density-heading" className="space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 id="density-heading" className="text-section font-semibold text-text-heading">
              Table Density &amp; Tabular Numerals
            </h2>
            <div
              role="group"
              aria-label="Table density"
              className="inline-flex rounded-control border border-border bg-raised p-0.5"
            >
              {DENSITY_OPTIONS.map((opt) => {
                const active = density === opt.value;
                return (
                  <button
                    key={opt.value}
                    type="button"
                    aria-pressed={active}
                    onClick={() => setDensity(opt.value)}
                    className={`rounded-control px-2.5 py-1 text-label font-medium transition-colors ${
                      active ? "bg-accent text-accent-fg" : "text-text-primary hover:bg-panel"
                    }`}
                  >
                    {opt.label}
                  </button>
                );
              })}
            </div>
          </div>

          <div className="overflow-x-auto rounded-panel border border-border bg-panel">
            <table className="w-full border-collapse text-left text-table">
              <thead>
                <tr className="border-b border-border bg-raised text-label uppercase tracking-wide text-text-muted">
                  <th className="sticky left-0 bg-raised px-3 py-2 font-medium whitespace-nowrap">
                    Symbol
                  </th>
                  <th className="px-3 py-2 text-right font-medium whitespace-nowrap">LTP</th>
                  <th className="px-3 py-2 text-right font-medium whitespace-nowrap">
                    Value (Grouped)
                  </th>
                  <th className="px-3 py-2 text-right font-medium whitespace-nowrap">Compact</th>
                  <th className="px-3 py-2 text-right font-medium whitespace-nowrap">Day Change</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {SAMPLE_HOLDINGS.map((row) => {
                  const delta = formatSignedDelta(row.delta);
                  return (
                    <tr key={row.symbol} className="group table-row-density hover:bg-raised">
                      <td className="sticky left-0 bg-panel px-3 font-medium whitespace-nowrap text-text-heading group-hover:bg-raised">
                        {row.symbol}
                      </td>
                      <td className="tabular-nums-mono px-3 text-right whitespace-nowrap">
                        {formatInr(row.ltp)}
                      </td>
                      <td className="tabular-nums-mono px-3 text-right whitespace-nowrap">
                        {formatInr(row.value)}
                      </td>
                      <td className="tabular-nums-mono px-3 text-right whitespace-nowrap">
                        {formatInrCompact(row.value)}
                      </td>
                      <td
                        className={`tabular-nums-mono px-3 text-right font-medium whitespace-nowrap ${deltaColorClass(delta.direction)}`}
                        aria-label={delta.ariaLabel}
                      >
                        {delta.text}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </section>

        <TokenSwatchGrid theme={resolvedTheme} />
      </main>
    </div>
  );
}
