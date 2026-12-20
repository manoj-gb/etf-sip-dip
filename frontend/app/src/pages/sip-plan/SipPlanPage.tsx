import { useQuery } from "@tanstack/react-query";
import { FormEvent, useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { apiFetch } from "../../api/client";
import { useAction } from "../../api/useAction";
import {
  Badge,
  Button,
  EmptyState,
  Input,
  NumberInput,
  StickyActionBar,
} from "../../design-system";
import { moneyText, PageHeader, QueryGate } from "../page-kit";

interface Allocation {
  symbol: string;
  target_weight: number;
}

interface Plan {
  id: number;
  name: string;
  status: string;
  monthly_budget_inr: number;
  allocations: Allocation[];
  month?: { trading_days?: number; budget_inr?: number; deployed_inr?: number } | null;
}

interface PreviewDecision {
  verdict: string;
  reasons?: { code: string }[];
}

interface CalendarDay {
  date: string;
  is_trading_day?: boolean;
  trading?: boolean;
}

function parseLegs(raw: string): Allocation[] {
  return raw
    .split("\n")
    .map((line) => line.trim())
    .filter(Boolean)
    .map((line) => {
      const [symbol, weight] = line.split(/\s+/);
      return { symbol, target_weight: Number(weight) };
    });
}

function istYearMonth(now = new Date()): string {
  return new Intl.DateTimeFormat("en-CA", {
    timeZone: "Asia/Kolkata",
    year: "numeric",
    month: "2-digit",
  })
    .format(now)
    .slice(0, 7);
}

function quotaText(budget: string, tradingDays: number | null): string {
  const rupees = Number(budget);
  if (!Number.isFinite(rupees) || tradingDays === null || tradingDays <= 0) {
    return "Daily quota unavailable";
  }
  const paise = Math.round(rupees * 100);
  const daily = Math.floor(paise / tradingDays);
  return moneyText((daily / 100).toFixed(2));
}

export function SipPlanPage() {
  const [name, setName] = useState("Dip SIP");
  const [budget, setBudget] = useState("40000");
  const [legs, setLegs] = useState("SMALLCAP 0.4\nMIDCAP 0.3\nNEXT50 0.3");
  const [note, setNote] = useState<string | null>(null);
  const [previews, setPreviews] = useState<Record<number, string>>({});

  const plansQuery = useQuery({
    queryKey: ["plans"],
    queryFn: ({ signal }) => apiFetch<Plan[]>("/plans", { signal }),
  });

  const configQuery = useQuery({
    queryKey: ["config"],
    queryFn: ({ signal }) =>
      apiFetch<{ sip?: { monthly_budget_inr?: number } }>("/config", { signal }),
  });

  const month = istYearMonth();
  const calendarQuery = useQuery({
    queryKey: ["calendar", month],
    queryFn: ({ signal }) =>
      apiFetch<CalendarDay[]>(`/calendar?month=${encodeURIComponent(month)}`, { signal }),
  });

  const allocations = useMemo(() => parseLegs(legs), [legs]);
  const weightSum = allocations.reduce(
    (sum, leg) => sum + (Number.isFinite(leg.target_weight) ? leg.target_weight : 0),
    0,
  );
  const weightsValid =
    allocations.length > 0 &&
    allocations.every(
      (leg) => leg.symbol && Number.isFinite(leg.target_weight) && leg.target_weight >= 0,
    ) &&
    Math.abs(weightSum - 1) < 0.0001;

  const tradingDays = calendarQuery.data
    ? calendarQuery.data.filter((day) => day.is_trading_day || day.trading).length
    : null;

  const createAction = useAction<{ allocations: Allocation[] }, Plan>({
    actionKey: "plan-create",
    fn: (input, ctx) =>
      apiFetch<Plan>("/plans", {
        method: "POST",
        body: {
          name,
          monthly_budget_inr: Number(budget),
          allocations: input.allocations,
        },
        idempotencyKey: ctx.idempotencyKey,
      }),
    invalidateKeys: [["plans"]],
    onSuccess: () => setNote(null),
    onError: (err) => setNote(err.message),
  });

  const activateAction = useAction<number, Plan>({
    actionKey: "plan-activate",
    fn: (id, ctx) =>
      apiFetch<Plan>(`/plans/${id}/activate`, {
        method: "POST",
        idempotencyKey: ctx.idempotencyKey,
      }),
    invalidateKeys: [["plans"]],
    onError: (err) => setNote(err.message),
  });

  const previewAction = useAction<number, PreviewDecision>({
    actionKey: "plan-preview",
    fn: (id, ctx) =>
      apiFetch<PreviewDecision>(`/plans/${id}/preview`, {
        method: "POST",
        idempotencyKey: ctx.idempotencyKey,
      }),
    onError: (err) => setNote(err.message),
  });

  const submitDraft = () => {
    if (!weightsValid) {
      setNote("Weights must sum to 1.");
      return;
    }
    createAction.execute({ allocations });
  };

  const onCreate = (event: FormEvent) => {
    event.preventDefault();
    submitDraft();
  };

  const runPreview = async (id: number) => {
    const decision = await previewAction.execute(id);
    if (!decision) return;
    const reasons = (decision.reasons || []).map((reason) => reason.code).join(", ");
    setPreviews((prev) => ({
      ...prev,
      [id]: `${decision.verdict}${reasons ? ` (${reasons})` : ""}`,
    }));
  };

  const plans = plansQuery.data ?? [];
  const configBudget = configQuery.data?.sip?.monthly_budget_inr;

  return (
    <div className="space-y-6 pb-20 sm:pb-0">
      <PageHeader
        title="SIP Plan"
        description="Monthly budget, ETF basket target weights (must sum to 1), and a dry-run of today's dip decision."
        actions={
          <Link to="/backtests">
            <Button variant="secondary" size="sm">
              Run backtest
            </Button>
          </Link>
        }
      />

      <form
        className="space-y-3 rounded-panel border border-border bg-panel p-4"
        onSubmit={onCreate}
      >
        <h2 className="text-section font-semibold text-text-heading">New plan</h2>
        <Input
          label="Name"
          value={name}
          onChange={(event) => setName(event.target.value)}
          required
        />
        <NumberInput label="Monthly budget (Rs)" value={budget} onValueChange={setBudget} />
        {configBudget !== undefined && (
          <p className="text-label text-text-muted">
            Config default budget {moneyText(configBudget)}
          </p>
        )}
        <label className="flex flex-col gap-1">
          <span className="text-label font-medium text-text-primary">
            Allocations, one per line: SYMBOL weight
          </span>
          <textarea
            className="min-h-[96px] rounded-control border border-border bg-raised p-2.5 text-control text-text-heading focus:border-accent focus:outline-none"
            value={legs}
            onChange={(event) => setLegs(event.target.value)}
            aria-invalid={!weightsValid}
          />
        </label>
        <div className="rounded-control border border-border bg-raised p-3 text-table">
          <p className="text-text-heading">Live allocation preview</p>
          <ul className="mt-1 space-y-0.5 text-text-primary">
            {allocations.map((leg) => (
              <li key={`${leg.symbol}-${leg.target_weight}`}>
                {leg.symbol || "—"}{" "}
                {(Number.isFinite(leg.target_weight) ? leg.target_weight : 0) * 100}%
              </li>
            ))}
          </ul>
          <p className="mt-2 tabular-nums-mono text-text-muted">
            Weight sum {weightSum.toFixed(2)}
          </p>
          {!weightsValid && (
            <p role="alert" className="mt-1 text-down">
              Weights must sum to 1.
            </p>
          )}
          <p className="mt-2 text-text-primary">Daily quota {quotaText(budget, tradingDays)}</p>
          <p className="text-text-muted">Estimated charges unavailable</p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Button
            variant="primary"
            type="submit"
            loading={createAction.isPending}
            disabled={!weightsValid}
          >
            Create draft
          </Button>
          <Button
            type="button"
            loading={createAction.isPending}
            onClick={() => createAction.execute({ allocations: [] })}
          >
            Create from screener basket
          </Button>
        </div>
        {note && (
          <p role="alert" className="text-table text-down">
            {note}
          </p>
        )}
      </form>

      <QueryGate
        isPending={plansQuery.isPending}
        error={plansQuery.error}
        onRetry={() => void plansQuery.refetch()}
        pendingLabel="Loading SIP plans"
      >
        {plans.length === 0 ? (
          <EmptyState
            title="No plans yet"
            description="Add ETFs from the screener, or type symbols above."
          />
        ) : (
          <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
            {plans.map((plan) => (
              <article
                key={plan.id}
                className="space-y-3 rounded-panel border border-border bg-panel p-4"
              >
                <div className="flex items-center justify-between gap-2">
                  <h2 className="text-section font-semibold text-text-heading">{plan.name}</h2>
                  <Badge tone={plan.status === "active" ? "up" : "neutral"}>{plan.status}</Badge>
                </div>
                <p className="text-table text-text-primary">
                  {moneyText(plan.monthly_budget_inr)} / month
                </p>
                <p className="text-table text-text-muted">
                  {plan.allocations.map((leg) => `${leg.symbol} ${leg.target_weight}`).join(", ")}
                </p>
                {plan.month && (
                  <p className="text-label text-text-muted">
                    {plan.month.trading_days ?? "—"} trading days · deployed{" "}
                    {moneyText(plan.month.deployed_inr)}
                  </p>
                )}
                <div className="flex flex-wrap gap-2">
                  <Button
                    size="sm"
                    onClick={() => activateAction.execute(plan.id)}
                    disabled={plan.status === "active"}
                  >
                    Activate
                  </Button>
                  <Button size="sm" onClick={() => void runPreview(plan.id)}>
                    Preview today
                  </Button>
                </div>
                {previews[plan.id] && (
                  <p className="text-table text-text-primary">{previews[plan.id]}</p>
                )}
              </article>
            ))}
          </div>
        )}
      </QueryGate>

      <StickyActionBar>
        <Button
          variant="primary"
          disabled={!weightsValid}
          loading={createAction.isPending}
          onClick={submitDraft}
        >
          Create draft
        </Button>
      </StickyActionBar>
    </div>
  );
}
