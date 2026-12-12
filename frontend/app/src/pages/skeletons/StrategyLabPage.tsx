import { CheckCircle2, Circle, Lock } from "lucide-react";
import { Badge, KeyValueList } from "../../design-system";
import { formatInrCompact } from "../../lib/format";

export interface StrategyLabPrerequisite {
  id: string;
  label: string;
  detail: string;
  met: boolean;
}

export interface StrategyLabPageProps {
  currentHoldingsInr?: number;
  unlockThresholdInr?: number;
  prerequisites?: readonly StrategyLabPrerequisite[];
}

const DEFAULT_PREREQUISITES: readonly StrategyLabPrerequisite[] = [
  {
    id: "holdings",
    label: "ETF holdings threshold reached",
    detail: "Accumulate ₹3.00 L in core ETF SIP holdings before unlocking Strategy Lab.",
    met: false,
  },
  {
    id: "paper-days",
    label: "30 completed paper-SIP trading days",
    detail: "21 / 30 sessions verified in sip.decisions with zero replay mismatches.",
    met: false,
  },
  {
    id: "kill-switch",
    label: "Kill switch drill completed",
    detail: "Engaged and released once in paper mode with audit trail recorded.",
    met: true,
  },
  {
    id: "risk-limits",
    label: "Risk & drawdown limits reviewed",
    detail: "Configured max daily capital, slippage guard, and circuit-breaker policy.",
    met: true,
  },
];

const FUTURE_TABS = [
  "Catalogue",
  "Builder",
  "Backtest scorecard",
  "Deployed",
  "Portfolio",
  "Execution log",
] as const;

/**
 * Locked Strategy Lab view (US2 / design.md section 5.9).
 * Shows progress toward the holdings unlock threshold and prerequisites checklist
 * instead of a blank or error page. Strategy execution itself is spec-only (008).
 */
export function StrategyLabPage({
  currentHoldingsInr = 140_000,
  unlockThresholdInr = 300_000,
  prerequisites = DEFAULT_PREREQUISITES,
}: StrategyLabPageProps) {
  const pct = Math.min(
    100,
    Math.max(0, Math.round((currentHoldingsInr / unlockThresholdInr) * 100)),
  );
  const metCount = prerequisites.filter((p) => p.met).length;

  const currentLabel = formatInrCompact(String(currentHoldingsInr));
  const thresholdLabel = formatInrCompact(String(unlockThresholdInr));
  const remainingLabel = formatInrCompact(
    String(Math.max(0, unlockThresholdInr - currentHoldingsInr)),
  );

  return (
    <div className="space-y-6">
      <header className="flex flex-wrap items-start justify-between gap-4">
        <div className="flex items-start gap-3">
          <div className="mt-0.5 flex h-9 w-9 shrink-0 items-center justify-center rounded-panel border border-border bg-panel text-warn">
            <Lock className="h-4 w-4" aria-hidden="true" />
          </div>
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <h1 className="font-display text-page font-bold text-text-heading">Strategy Lab</h1>
              <Badge tone="warn">LOCKED</Badge>
            </div>
            <p className="mt-1 text-body text-text-muted">
              Unlocks after your core ETF SIP holdings cross the configured capital threshold and
              safety prerequisites are complete.
            </p>
          </div>
        </div>
      </header>

      <section
        aria-labelledby="unlock-progress-heading"
        className="rounded-panel border border-border bg-panel p-5"
      >
        <div className="flex flex-wrap items-baseline justify-between gap-2">
          <h2 id="unlock-progress-heading" className="text-section font-semibold text-text-heading">
            Unlock Progress
          </h2>
          <span className="tabular-nums-mono text-body font-semibold text-text-heading">
            {currentLabel} of {thresholdLabel} ({pct}%)
          </span>
        </div>

        <div
          role="progressbar"
          aria-label="Strategy Lab unlock progress"
          aria-valuemin={0}
          aria-valuemax={unlockThresholdInr}
          aria-valuenow={currentHoldingsInr}
          aria-valuetext={`${currentLabel} of ${thresholdLabel} (${pct}%)`}
          className="mt-3 h-3 w-full overflow-hidden rounded-control border border-border bg-raised"
        >
          <div className="h-full bg-accent transition-all" style={{ width: `${pct}%` }} />
        </div>

        <p className="mt-2 text-label text-text-muted">
          Remaining to threshold:{" "}
          <span className="tabular-nums-mono font-medium text-text-primary">{remainingLabel}</span>{" "}
          (configurable in Settings -&gt; Strategy Lab).
        </p>
      </section>

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
        <section
          aria-labelledby="prereq-heading"
          className="rounded-panel border border-border bg-panel p-5 lg:col-span-2"
        >
          <div className="flex items-center justify-between gap-2">
            <h2 id="prereq-heading" className="text-section font-semibold text-text-heading">
              Prerequisites Checklist
            </h2>
            <span className="tabular-nums-mono text-label text-text-muted">
              {metCount} / {prerequisites.length} complete
            </span>
          </div>

          <ul className="mt-4 divide-y divide-border">
            {prerequisites.map((item) => (
              <li key={item.id} className="flex items-start gap-3 py-3 first:pt-0 last:pb-0">
                {item.met ? (
                  <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-up" aria-label="Complete" />
                ) : (
                  <Circle
                    className="mt-0.5 h-4 w-4 shrink-0 text-text-muted"
                    aria-label="Pending"
                  />
                )}
                <div className="min-w-0 flex-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="text-body font-medium text-text-heading">{item.label}</span>
                    <Badge tone={item.met ? "up" : "neutral"}>
                      {item.met ? "DONE" : "PENDING"}
                    </Badge>
                  </div>
                  <p className="mt-0.5 text-label text-text-muted">{item.detail}</p>
                </div>
              </li>
            ))}
          </ul>
        </section>

        <section
          aria-labelledby="planned-modules-heading"
          className="space-y-4 rounded-panel border border-border bg-panel p-5"
        >
          <h2 id="planned-modules-heading" className="text-section font-semibold text-text-heading">
            Modules Unlocked Later
          </h2>
          <p className="text-label text-text-muted">
            Spec-only (008). These tabs activate once all prerequisites above pass:
          </p>
          <div className="flex flex-wrap gap-1.5">
            {FUTURE_TABS.map((tab) => (
              <span
                key={tab}
                className="inline-flex items-center gap-1 rounded-control border border-border bg-raised px-2 py-1 text-label text-text-muted"
              >
                <Lock className="h-3 w-3" aria-hidden="true" />
                {tab}
              </span>
            ))}
          </div>
          <KeyValueList
            items={[
              { label: "Current Mode", value: "PAPER ONLY" },
              { label: "Spec Reference", value: "008-strategy-lab" },
              { label: "Gate", value: "Holdings + Audit" },
            ]}
          />
        </section>
      </div>
    </div>
  );
}
