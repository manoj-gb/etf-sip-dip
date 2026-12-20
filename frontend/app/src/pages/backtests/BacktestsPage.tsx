import { FormEvent, useState } from "react";
import { apiFetch } from "../../api/client";
import { useAction } from "../../api/useAction";
import {
  Button,
  DataTable,
  EmptyState,
  EquityCurve,
  HeatmapCalendar,
  Input,
  NumberInput,
  StatCard,
  Tabs,
  TabsContent,
  TabsList,
  TabsTrigger,
  type HeatmapDay,
} from "../../design-system";
import type { ColumnDef } from "@tanstack/react-table";
import { moneyText, PageHeader, rateText } from "../page-kit";

interface EtfLeg {
  symbol: string;
  weight: number;
}

interface BacktestMetrics {
  xirr?: number | null;
  max_drawdown?: number | null;
  avg_cost_inr?: number | null;
  buy_days?: number;
  charges_inr?: number | null;
}

interface BacktestResult {
  strategy: string;
  metrics: BacktestMetrics;
  equity_curve?: { date?: string; value_inr: number }[];
  heatmap?: { date: string; buy: boolean }[];
}

interface BacktestRun {
  id: number;
  status: string;
  error?: string | null;
  disclaimer?: string;
  results?: BacktestResult[];
}

interface HistoryCheck {
  window_years: number;
  truncated?: boolean;
  series?: { symbol: string; min?: number | null; median?: number | null; max?: number | null }[];
  disclaimer?: string;
}

interface ProjectionScenario {
  cagr: number;
  corpus_inr: number;
  after_tax: { corpus_inr: number; tax_inr: number };
  curve: { corpus_inr: number }[];
}

interface ProjectionResult {
  invested_inr: number;
  required_cagr_for_target?: number | null;
  required_cagr_after_tax_for_target?: number | null;
  disclaimer?: string;
  scenarios: ProjectionScenario[];
}

function parseEtfs(raw: string): EtfLeg[] {
  return String(raw)
    .split(",")
    .map((part) => part.trim())
    .filter(Boolean)
    .map((part) => {
      const [symbol, weight] = part.split(":");
      return { symbol: (symbol ?? "").trim(), weight: weight ? Number(weight) : 0 };
    });
}

const RESULT_COLS: ColumnDef<BacktestResult, unknown>[] = [
  { accessorKey: "strategy", header: "Strategy" },
  { id: "xirr", header: "XIRR", cell: ({ row }) => rateText(row.original.metrics.xirr) },
  { id: "dd", header: "Max DD", cell: ({ row }) => rateText(row.original.metrics.max_drawdown) },
  {
    id: "avg",
    header: "Avg cost",
    cell: ({ row }) =>
      row.original.metrics.avg_cost_inr == null
        ? "n/a"
        : moneyText(row.original.metrics.avg_cost_inr),
  },
  { id: "buys", header: "Buy days", cell: ({ row }) => row.original.metrics.buy_days ?? "—" },
  {
    id: "charges",
    header: "Charges",
    cell: ({ row }) => moneyText(row.original.metrics.charges_inr),
  },
];

export function BacktestsPage() {
  const [etfs, setEtfs] = useState("AAA:0.5, BBB:0.5");
  const [from, setFrom] = useState("2020-01-01");
  const [to, setTo] = useState("2026-12-01");
  const [budget, setBudget] = useState("10000");
  const [model, setModel] = useState("");
  const [btError, setBtError] = useState<string | null>(null);
  const [run, setRun] = useState<BacktestRun | null>(null);
  const [history, setHistory] = useState<HistoryCheck | null>(null);

  const [monthly, setMonthly] = useState("20000");
  const [years, setYears] = useState("10");
  const [step, setStep] = useState("0");
  const [target, setTarget] = useState("30000000");
  const [cagr, setCagr] = useState("0.12, 0.18, 0.25, 0.40");
  const [goalError, setGoalError] = useState<string | null>(null);
  const [projection, setProjection] = useState<ProjectionResult | null>(null);

  const backtestAction = useAction<void, void>({
    actionKey: "backtest-run",
    fn: async (_input, ctx) => {
      setBtError(null);
      const legs = parseEtfs(etfs);
      const body: Record<string, unknown> = {
        etfs: legs,
        date_from: from,
        date_to: to,
        monthly_budget_inr: Number(budget),
      };
      const gating = model.trim();
      if (gating) body.include_ml_gating_model = gating;
      const started = await apiFetch<{ id: number }>("/backtests", {
        method: "POST",
        body,
        idempotencyKey: ctx.idempotencyKey,
      });
      const loaded = await apiFetch<BacktestRun>(`/backtests/${started.id}`);
      if (loaded.status === "failed") {
        setBtError(loaded.error || "Backtest failed");
        setRun(loaded);
        return;
      }
      const symbols = legs.map((leg) => leg.symbol).join(",");
      const check = await apiFetch<HistoryCheck>(
        `/projections/history-check?symbols=${encodeURIComponent(symbols)}`,
      );
      setRun(loaded);
      setHistory(check);
    },
    onError: (err) => setBtError(err.message),
  });

  const projectAction = useAction<void, ProjectionResult>({
    actionKey: "goal-project",
    fn: async (_input, ctx) => {
      setGoalError(null);
      const scenarios = cagr
        .split(",")
        .map((item) => Number(item.trim()))
        .filter((item) => Number.isFinite(item));
      const targetRaw = target.trim();
      return apiFetch<ProjectionResult>("/projections", {
        method: "POST",
        body: {
          monthly_inr: Number(monthly),
          years: Number(years),
          cagr_scenarios: scenarios,
          step_up_pct_per_year: Number(step || 0),
          target_corpus_inr: targetRaw ? Number(targetRaw) : null,
        },
        idempotencyKey: ctx.idempotencyKey,
      });
    },
    onSuccess: (body) => setProjection(body),
    onError: (err) => setGoalError(err.message),
  });

  const onBacktest = (event: FormEvent) => {
    event.preventDefault();
    backtestAction.execute();
  };

  const onProject = (event: FormEvent) => {
    event.preventDefault();
    projectAction.execute();
  };

  const dip = (run?.results || []).find((row) => row.strategy === "dip_sip");
  const heatDays: HeatmapDay[] = (dip?.heatmap ?? []).map((cell) => ({
    date: cell.date,
    status: cell.buy ? "buy" : "skip",
  }));
  const equity = (dip?.equity_curve ?? []).map((point, index) => ({
    date: point.date ?? String(index),
    dipSip: point.value_inr,
    invested: 0,
  }));

  const scenarioCols: ColumnDef<ProjectionScenario, unknown>[] = [
    { id: "cagr", header: "CAGR", cell: ({ row }) => rateText(row.original.cagr) },
    { id: "pre", header: "Pre-tax", cell: ({ row }) => moneyText(row.original.corpus_inr) },
    {
      id: "after",
      header: "After tax",
      cell: ({ row }) => moneyText(row.original.after_tax.corpus_inr),
    },
    { id: "tax", header: "Tax", cell: ({ row }) => moneyText(row.original.after_tax.tax_inr) },
  ];

  return (
    <div className="space-y-6">
      <PageHeader
        title="Backtests"
        description="Paper replay of dip-SIP versus calendar SIP, plus a goal corpus projection. Past performance is not a guarantee."
      />

      <Tabs defaultValue="backtest">
        <TabsList>
          <TabsTrigger value="backtest">Backtest</TabsTrigger>
          <TabsTrigger value="goal">Goal projection</TabsTrigger>
        </TabsList>

        <TabsContent value="backtest">
          <form
            className="space-y-3 rounded-panel border border-border bg-panel p-4"
            onSubmit={onBacktest}
          >
            <h2 className="text-section font-semibold text-text-heading">Backtest</h2>
            <Input
              label="ETFs and weights"
              value={etfs}
              onChange={(event) => setEtfs(event.target.value)}
              required
            />
            <Input
              label="From"
              type="date"
              value={from}
              onChange={(event) => setFrom(event.target.value)}
              required
            />
            <Input
              label="To"
              type="date"
              value={to}
              onChange={(event) => setTo(event.target.value)}
              required
            />
            <NumberInput label="Monthly budget (Rs)" value={budget} onValueChange={setBudget} />
            <Input
              label="Gating model (optional)"
              value={model}
              placeholder="logreg"
              onChange={(event) => setModel(event.target.value)}
            />
            <Button variant="primary" type="submit" loading={backtestAction.isPending}>
              Run
            </Button>
            {btError && (
              <p id="bt-error" className="text-table text-down" role="alert">
                {btError}
              </p>
            )}
          </form>

          <section className="mt-4 rounded-panel border border-border bg-panel p-4">
            <h2 className="text-section font-semibold text-text-heading">
              Rolling {history?.window_years ?? ""}y SIP XIRR
            </h2>
            {history ? (
              <>
                <p className="mt-2 text-table text-text-primary">
                  {(history.series || [])
                    .map(
                      (row) =>
                        `${row.symbol}: ${rateText(row.min)} / ${rateText(row.median)} / ${rateText(row.max)}`,
                    )
                    .join(" · ") || "No window completed."}
                  {history.truncated ? " History is shorter than the window." : ""}
                </p>
                <p className="mt-2 text-label text-text-muted">{history.disclaimer}</p>
              </>
            ) : (
              <EmptyState
                title="Run a backtest"
                description="The rolling SIP strip loads for those symbols after a run."
              />
            )}
          </section>

          {run && (
            <div className="mt-4 space-y-4">
              <p className="text-label text-text-muted">{run.disclaimer}</p>
              <DataTable
                data={run.results ?? []}
                columns={RESULT_COLS}
                caption="Strategy comparison"
              />
              {equity.length > 1 && (
                <EquityCurve title="Dip-SIP equity" data={equity} subtitle="Paper ledger path" />
              )}
              {heatDays.length > 0 && <HeatmapCalendar title="Buy days" days={heatDays} />}
            </div>
          )}
        </TabsContent>

        <TabsContent value="goal">
          <form
            className="space-y-3 rounded-panel border border-border bg-panel p-4"
            onSubmit={onProject}
          >
            <h2 className="text-section font-semibold text-text-heading">Goal projection</h2>
            <NumberInput label="Monthly amount (Rs)" value={monthly} onValueChange={setMonthly} />
            <Input
              label="Years"
              type="number"
              min={1}
              max={80}
              value={years}
              onChange={(event) => setYears(event.target.value)}
            />
            <Input
              label="Step-up % per year"
              type="number"
              min={0}
              value={step}
              onChange={(event) => setStep(event.target.value)}
            />
            <NumberInput
              label="Target corpus (Rs, optional)"
              value={target}
              onValueChange={setTarget}
            />
            <Input
              label="CAGR scenarios"
              value={cagr}
              onChange={(event) => setCagr(event.target.value)}
              required
            />
            <Button variant="primary" type="submit" loading={projectAction.isPending}>
              Project
            </Button>
            {goalError && (
              <p className="text-table text-down" role="alert">
                {goalError}
              </p>
            )}
          </form>

          {projection && (
            <div className="mt-4 space-y-4">
              <p className="text-label text-text-muted">{projection.disclaimer}</p>
              <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
                <StatCard label="Invested" value={moneyText(projection.invested_inr)} />
                <StatCard
                  label="CAGR for target, pre-tax"
                  value={rateText(projection.required_cagr_for_target)}
                />
                <StatCard
                  label="CAGR for target, after tax"
                  value={rateText(projection.required_cagr_after_tax_for_target)}
                />
              </div>
              <DataTable
                data={projection.scenarios}
                columns={scenarioCols}
                caption="Projection scenarios"
              />
            </div>
          )}
        </TabsContent>
      </Tabs>
    </div>
  );
}
