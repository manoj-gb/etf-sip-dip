import { useQuery } from "@tanstack/react-query";
import { ArrowRight } from "lucide-react";
import { Link, useNavigate } from "react-router-dom";
import { apiFetch } from "../../api/client";
import {
  Badge,
  Button,
  EmptyState,
  HeatmapCalendar,
  KeyValueList,
  StatCard,
  Timeline,
  type HeatmapDay,
  type TimelineEvent,
} from "../../design-system";
import { formatSignedDelta } from "../../lib/format";
import { moneyText, PageHeader, QueryGate } from "../page-kit";

interface Plan {
  id: number;
  name: string;
  status: string;
  monthly_budget_inr: number;
  allocations: { symbol: string; target_weight: number }[];
}

interface Holding {
  symbol: string;
  qty: number;
  invested_inr: number;
  market_value_inr: number;
  unrealised_inr: number;
}

interface CashLedger {
  balanced: boolean;
  carry_inr: number;
  entries: unknown[];
}

interface Decision {
  id: string;
  trading_date: string;
  verdict: string;
  reasons?: { code: string }[];
  carry_after?: Record<string, number>;
}

interface AuditItem {
  id: number;
  ts: string;
  event_type: string;
  entity_id?: string;
  correlation_id?: string;
}

interface CalendarCell {
  date: string;
  trading: boolean;
  verdict?: string | null;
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

function sumField(rows: Holding[], key: "invested_inr" | "market_value_inr"): string {
  const total = rows.reduce((acc, row) => acc + Number(row[key] || 0), 0);
  return String(total);
}

export function OverviewPage() {
  const navigate = useNavigate();
  const plansQuery = useQuery({
    queryKey: ["plans"],
    queryFn: ({ signal }) => apiFetch<Plan[]>("/plans", { signal }),
  });
  const holdingsQuery = useQuery({
    queryKey: ["holdings"],
    queryFn: ({ signal }) => apiFetch<Holding[]>("/holdings", { signal }),
  });
  const cashQuery = useQuery({
    queryKey: ["ledger", "cash"],
    queryFn: ({ signal }) => apiFetch<CashLedger>("/ledger/cash", { signal }),
  });
  const decisionsQuery = useQuery({
    queryKey: ["decisions"],
    queryFn: ({ signal }) => apiFetch<Decision[]>("/decisions", { signal }),
  });
  const auditQuery = useQuery({
    queryKey: ["audit"],
    queryFn: ({ signal }) => apiFetch<{ items: AuditItem[] }>("/audit?limit=12", { signal }),
  });

  const activePlan =
    (plansQuery.data ?? []).find((plan) => plan.status === "active") ?? plansQuery.data?.[0];
  const month = istYearMonth();

  const calendarQuery = useQuery({
    queryKey: ["plans", activePlan?.id, "calendar", month],
    enabled: Boolean(activePlan?.id),
    queryFn: ({ signal }) =>
      apiFetch<CalendarCell[]>(
        `/plans/${activePlan!.id}/calendar?month=${encodeURIComponent(month)}`,
        { signal },
      ),
  });

  const pending =
    plansQuery.isPending ||
    holdingsQuery.isPending ||
    cashQuery.isPending ||
    decisionsQuery.isPending;
  const error = plansQuery.error || holdingsQuery.error || cashQuery.error || decisionsQuery.error;

  const plans = plansQuery.data ?? [];
  const holdings = holdingsQuery.data ?? [];
  const cash = cashQuery.data;
  const decisions = decisionsQuery.data ?? [];
  const latest = decisions[0];
  const heatDays: HeatmapDay[] = (calendarQuery.data ?? []).map((cell) => ({
    date: cell.date,
    status: !cell.trading
      ? "holiday"
      : cell.verdict === "BUY"
        ? "buy"
        : cell.verdict === "SKIP"
          ? "skip"
          : "skip",
  }));
  const events: TimelineEvent[] = (auditQuery.data?.items ?? []).map((item) => ({
    id: String(item.id),
    timestamp: item.ts,
    title: item.event_type,
    detail: item.entity_id,
    correlationId: item.correlation_id,
  }));

  return (
    <div className="space-y-6">
      <PageHeader
        title="Overview"
        description="Daily dip-aware ETF SIP status, carry-forward cash pool, and recent audit events."
        actions={
          <Link to="/sip-plan">
            <Button variant="primary" size="sm">
              Open SIP Plan
              <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
            </Button>
          </Link>
        }
      />

      <QueryGate
        isPending={pending}
        error={error}
        onRetry={() => {
          void plansQuery.refetch();
          void holdingsQuery.refetch();
          void cashQuery.refetch();
          void decisionsQuery.refetch();
        }}
        pendingLabel="Loading overview"
      >
        {plans.length === 0 ? (
          <EmptyState
            title="Create your SIP plan"
            description="The overview fills in after you draft a plan and the paper ledger has holdings or decisions."
            actionLabel="Go to SIP Plan"
            onAction={() => navigate("/sip-plan")}
          />
        ) : (
          <>
            {holdings.length > 0 && (
              <section
                aria-label="ETF ticker strip"
                className="flex flex-wrap items-center gap-4 overflow-x-auto rounded-panel border border-border bg-panel px-4 py-2 text-table"
              >
                {holdings.map((item) => {
                  const invested = Number(item.invested_inr || 0);
                  const market = Number(item.market_value_inr || 0);
                  const delta =
                    invested === 0 ? null : (((market - invested) / invested) * 100).toFixed(2);
                  const signed = formatSignedDelta(delta);
                  return (
                    <Link
                      key={item.symbol}
                      to={`/screener/${encodeURIComponent(item.symbol)}`}
                      className="inline-flex items-center gap-2 whitespace-nowrap hover:text-accent-text"
                    >
                      <span className="font-semibold text-text-heading">{item.symbol}</span>
                      <span className="tabular-nums-mono text-text-primary">
                        {moneyText(item.market_value_inr)}
                      </span>
                      <span
                        className={`tabular-nums-mono ${
                          signed.direction === "up"
                            ? "text-up"
                            : signed.direction === "down"
                              ? "text-down"
                              : "text-text-muted"
                        }`}
                      >
                        {signed.text}
                      </span>
                    </Link>
                  );
                })}
              </section>
            )}

            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
              <StatCard
                label="Portfolio Value"
                value={moneyText(sumField(holdings, "market_value_inr"))}
              />
              <StatCard
                label="Invested"
                value={moneyText(sumField(holdings, "invested_inr"))}
                subtitle="Paper ledger basis"
              />
              <StatCard label="This Month Carry" value={moneyText(cash?.carry_inr)} />
              <StatCard
                label="Cash invariant"
                value={cash?.balanced ? "Holds" : "Broken"}
                subtitle={activePlan ? activePlan.name : "No active plan"}
              />
            </div>

            <div className="grid grid-cols-1 gap-4 xl:grid-cols-3">
              <section className="space-y-3 rounded-panel border border-border bg-panel p-4 xl:col-span-2">
                <h2 className="text-section font-semibold text-text-heading">Allocation</h2>
                {activePlan?.allocations.length ? (
                  <KeyValueList
                    items={activePlan.allocations.map((leg) => ({
                      label: leg.symbol,
                      value: `${(leg.target_weight * 100).toFixed(0)}%`,
                    }))}
                  />
                ) : (
                  <p className="text-table text-text-muted">No allocations on the current plan.</p>
                )}
              </section>
              <section className="flex flex-col justify-between gap-4 rounded-panel border border-border bg-panel p-4">
                <div className="space-y-3">
                  <div className="flex items-center justify-between">
                    <h2 className="text-section font-semibold text-text-heading">
                      Today&apos;s Decision
                    </h2>
                    {latest ? (
                      <Badge
                        tone={
                          latest.verdict === "BUY"
                            ? "up"
                            : latest.verdict === "SKIP"
                              ? "warn"
                              : "neutral"
                        }
                      >
                        {latest.verdict}
                      </Badge>
                    ) : (
                      <Badge tone="warn">PENDING</Badge>
                    )}
                  </div>
                  <KeyValueList
                    items={[
                      { label: "Carry Pool", value: moneyText(cash?.carry_inr) },
                      { label: "Monthly budget", value: moneyText(activePlan?.monthly_budget_inr) },
                      {
                        label: "Reasons",
                        value:
                          (latest?.reasons || []).map((reason) => reason.code).join(", ") || "—",
                      },
                    ]}
                  />
                </div>
                <Link
                  to="/journal"
                  className="text-table font-medium text-accent-text hover:underline"
                >
                  Inspect Decision Journal -&gt;
                </Link>
              </section>
            </div>

            <div className="grid grid-cols-1 gap-4 xl:grid-cols-2">
              <HeatmapCalendar title="Month Decision Heatmap" days={heatDays} />
              <section className="space-y-3">
                <h2 className="text-section font-semibold text-text-heading">Recent Events</h2>
                {events.length === 0 ? (
                  <EmptyState
                    title="No audit events yet"
                    description="Orders, fills, and config changes appear here."
                  />
                ) : (
                  <Timeline events={events} />
                )}
              </section>
            </div>
          </>
        )}
      </QueryGate>
    </div>
  );
}
