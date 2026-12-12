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
    description: "Monthly ETF SIP budget, carry-forward cap, and dip allocation behaviour.",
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
      {
        key: "sip.max_carry_days",
        title: "Max Carry Days",
        description: "Force-deploy accumulated carry after this many consecutive skipped sessions.",
        type: "integer",
        default: 5,
        minimum: 1,
        maximum: 22,
        unit: "days",
      },
      {
        key: "sip.dip_reference",
        title: "Dip Reference Price",
        description: "Baseline price used to measure intraday dip percentage.",
        type: "string",
        enum: ["prev_close", "open", "vwap"],
        default: "prev_close",
      },
      {
        key: "sip.min_drop_pct",
        title: "Minimum Dip Threshold",
        description: "Percentage drop required to trigger a buy decision.",
        type: "number",
        default: 0.5,
        minimum: 0,
        maximum: 10,
        unit: "%",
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
        description: "Time when daily dip evaluation captures quotes and places orders.",
        type: "string",
        format: "time",
        default: "15:10",
      },
      {
        key: "schedule.order_cutoff",
        title: "Order Reconciliation Cutoff (IST)",
        description: "Cancel unfilled limit orders and reconcile fills into paper/live ledger.",
        type: "string",
        format: "time",
        default: "15:25",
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
        key: "risk.max_daily_order_inr",
        title: "Max Daily Order Cap",
        description: "Hard ceiling on combined order notional per trading session.",
        type: "number",
        format: "currency-inr",
        default: "25000",
        minimum: 1000,
        unit: "INR",
      },
    ],
  },
  {
    id: "ml",
    title: "ML",
    description: "Model lab shadow scoring and promotion thresholds.",
    properties: [
      {
        key: "ml.shadow_only",
        title: "Shadow Mode Only",
        description: "Score predictions without gating SIP orders until models beat baselines.",
        type: "boolean",
        default: true,
      },
      {
        key: "ml.jev_api_key",
        title: "Jev API Key",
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
