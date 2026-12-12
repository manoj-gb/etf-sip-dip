import type { ConfigGroupSchema, ConfigValue } from "./ConfigField";

/**
 * Fixture JSON Schema mirroring docs/architecture/config-reference.md.
 * Used until backend exposes GET /api/v1/config/schema, and as deterministic
 * test/Storybook input.
 */
export const CONFIG_SCHEMA_FIXTURE: readonly ConfigGroupSchema[] = [
  {
    id: "sip",
    title: "SIP",
    description: "Monthly ETF SIP budget for the active plan.",
    properties: [
      {
        key: "sip.monthly_budget_inr",
        title: "Monthly Budget",
        description: "Target capital allocated across trading days in the month (INR).",
        type: "number",
        format: "currency-inr",
        default: "30000",
        minimum: 1000,
        maximum: 10000000,
        unit: "INR",
      },
    ],
  },
  {
    id: "dip_rules",
    title: "Dip rules",
    description: "Down-day threshold, reference price, and month-end force deploy.",
    properties: [
      {
        key: "dip_rules.reference_price",
        title: "Dip Reference Price",
        description: "Baseline price used to measure the dip percentage.",
        type: "string",
        enum: ["prev_close", "open", "vwap", "sma_n"],
        default: "prev_close",
      },
      {
        key: "dip_rules.min_drop_pct",
        title: "Minimum Dip Threshold",
        description: "Down-day threshold: price below the reference by at least this percent.",
        type: "number",
        default: 0,
        minimum: 0,
        maximum: 10,
        unit: "%",
      },
      {
        key: "dip_rules.force_deploy_last_n_days",
        title: "Force Deploy Last N Days",
        description: "Force-deploy accumulated carry in the last N trading days of the month.",
        type: "integer",
        default: 2,
        minimum: 1,
        maximum: 22,
        unit: "days",
      },
    ],
  },
  {
    id: "schedule",
    title: "Schedule",
    description: "IST execution windows driven by trading_calendar.",
    properties: [
      {
        key: "schedule.token_refresh",
        title: "Broker Token Refresh (IST)",
        description: "Daily pre-market broker token check / TOTP renewal.",
        type: "string",
        format: "time",
        default: "08:30",
      },
      {
        key: "schedule.decision_window_start",
        title: "Decision Window Start (IST)",
        description: "Earliest time the daily dip evaluation may run.",
        type: "string",
        format: "time",
        default: "15:00",
      },
      {
        key: "schedule.decision_window_end",
        title: "Decision Window End (IST)",
        description: "Latest time for the decision and first order.",
        type: "string",
        format: "time",
        default: "15:15",
      },
      {
        key: "schedule.order_cutoff",
        title: "Order Cutoff (IST)",
        description: "Cancel unfilled limit orders and reconcile fills into the paper/live ledger.",
        type: "string",
        format: "time",
        default: "15:20",
      },
    ],
  },
  {
    id: "risk",
    title: "Risk",
    description: "Hard execution guardrails enforced server-side by GuardedBroker.",
    properties: [
      {
        key: "risk.mode",
        title: "Execution Mode",
        description:
          "Paper is always default; switching to live requires checklist + typed confirm.",
        type: "string",
        enum: ["paper", "live"],
        default: "paper",
      },
      {
        key: "risk.kill_switch",
        title: "Kill Switch",
        description: "Immediately halts new automated decisions and order submissions.",
        type: "boolean",
        default: false,
      },
      {
        key: "risk.max_inr_per_day",
        title: "Max INR Per Day",
        description: "Hard ceiling on combined order notional per trading session.",
        type: "number",
        format: "currency-inr",
        default: "100000",
        minimum: 1000,
        unit: "INR",
      },
      {
        key: "risk.max_orders_per_day",
        title: "Max Orders Per Day",
        description: "Hard ceiling on automated order count per trading session.",
        type: "integer",
        default: 6,
        minimum: 1,
        maximum: 50,
        unit: "orders",
      },
      {
        key: "risk.max_single_order_inr",
        title: "Max Single Order",
        description: "Hard ceiling on a single order notional.",
        type: "number",
        format: "currency-inr",
        default: "50000",
        minimum: 500,
        unit: "INR",
      },
    ],
  },
  {
    id: "ml",
    title: "ML",
    description: "Model lab shadow scoring and promotion thresholds.",
    properties: [
      ...(
        [
          "baseline_always",
          "baseline_dip",
          "logreg",
          "hgb",
          "xgb",
          "lgbm",
          "ensemble",
          "jev",
        ] as const
      ).map((model) => ({
        key: `ml.mode_per_model.${model}`,
        title:
          model === "baseline_always"
            ? "Baseline always mode"
            : model === "baseline_dip"
              ? "Baseline dip mode"
              : model === "logreg"
                ? "Logreg mode"
                : model === "hgb"
                  ? "Hgb mode"
                  : model === "xgb"
                    ? "Xgb mode"
                    : model === "lgbm"
                      ? "Lgbm mode"
                      : model === "ensemble"
                        ? "Ensemble mode"
                        : "Jev mode",
        description: "off ignores the model, shadow records it, gating lets it block buys.",
        type: "string" as const,
        enum: ["off", "shadow", "gating"],
        default: "shadow",
      })),
      {
        key: "TYPESAFE_API_KEY",
        title: "Typesafe API Key",
        description: "Secret credential — never editable or echoed via UI config.",
        type: "string",
        default: "",
      },
    ],
  },
  {
    id: "strategy_lab",
    title: "Strategy Lab",
    description: "Unlock gate thresholds for future Strategy Lab module (spec 008).",
    properties: [
      {
        key: "strategy_lab.unlock_holdings_inr",
        title: "Unlock Holdings Threshold",
        description: "Minimum core ETF holdings required before Strategy Lab unlocks.",
        type: "number",
        format: "currency-inr",
        default: "300000",
        minimum: 50000,
        unit: "INR",
      },
    ],
  },
];

export function buildDefaultConfigValues(
  groups: readonly ConfigGroupSchema[] = CONFIG_SCHEMA_FIXTURE,
): Record<string, ConfigValue> {
  const out: Record<string, ConfigValue> = {};
  for (const g of groups) {
    for (const p of g.properties) {
      out[p.key] = p.default;
    }
  }
  return out;
}
