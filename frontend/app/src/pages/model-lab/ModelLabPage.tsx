import { useQuery } from "@tanstack/react-query";
import type { ColumnDef } from "@tanstack/react-table";
import { useMemo, useState } from "react";
import { ApiError, apiFetch } from "../../api/client";
import { useAction } from "../../api/useAction";
import {
  Button,
  CalibrationCurve,
  ConfirmDialog,
  ConfusionMatrix,
  DataTable,
  EmptyState,
  Select,
  Sparkline,
} from "../../design-system";
import { PageHeader, QueryGate } from "../page-kit";

interface LeaderboardRow {
  model: string;
  mode: string;
  accuracy?: number;
  precision?: number;
  recall?: number;
  f1?: number;
  roc_auc?: number;
  brier?: number;
  n?: number;
}

interface DriftPayload {
  flags?: { feature: string; psi: number }[];
}

interface MetricsPayload {
  confusion?: number[][];
  calibration?: {
    lower: number;
    upper: number;
    mean_predicted: number;
    fraction_positive: number;
    count: number;
  }[];
}

interface HistoryPoint {
  computed_on: string;
  value?: number | null;
}

interface PredictionRow {
  id: number | string;
  as_of: string;
  symbol: string;
  label: string;
  p_up?: number;
  outcome?: { actual_up?: boolean; correct?: boolean | null };
}

interface Eligibility {
  eligible: boolean;
  metric?: string;
  reasons?: string[];
}

function num(value: unknown): string {
  if (value == null) return "—";
  const parsed = Number(value);
  return Number.isFinite(parsed) ? parsed.toFixed(3) : "—";
}

export function ModelLabPage() {
  const [selected, setSelected] = useState("");
  const [chartScope, setChartScope] = useState("live_30d");
  const [matrixScope, setMatrixScope] = useState("walk_forward");
  const [runStatus, setRunStatus] = useState<string | null>(null);
  const [explainText, setExplainText] = useState<string | null>(null);
  const [promoteOpen, setPromoteOpen] = useState(false);

  const leaderboardQuery = useQuery({
    queryKey: ["ml", "leaderboard", "walk_forward"],
    queryFn: ({ signal }) =>
      apiFetch<LeaderboardRow[]>("/ml/leaderboard?scope=walk_forward", { signal }),
  });

  const configQuery = useQuery({
    queryKey: ["config"],
    queryFn: ({ signal }) =>
      apiFetch<{ ml?: { enabled_models?: string[]; mode_per_model?: Record<string, string> } }>(
        "/config",
        {
          signal,
        },
      ),
  });

  const driftQuery = useQuery({
    queryKey: ["ml", "drift"],
    queryFn: ({ signal }) => apiFetch<DriftPayload>("/ml/drift", { signal }),
  });

  const historyQuery = useQuery({
    queryKey: ["ml", "history", selected, chartScope],
    enabled: Boolean(selected),
    queryFn: ({ signal }) =>
      apiFetch<HistoryPoint[]>(
        `/ml/models/${encodeURIComponent(selected)}/metrics/history?metric=f1&scope=${encodeURIComponent(chartScope)}`,
        { signal },
      ),
  });

  const metricsQuery = useQuery({
    queryKey: ["ml", "metrics", selected, matrixScope],
    enabled: Boolean(selected),
    queryFn: async ({ signal }) => {
      try {
        return await apiFetch<MetricsPayload>(
          `/ml/models/${encodeURIComponent(selected)}/metrics?scope=${encodeURIComponent(matrixScope)}`,
          { signal },
        );
      } catch (err) {
        if (err instanceof ApiError && err.status === 404) return null;
        throw err;
      }
    },
  });

  const predictionsQuery = useQuery({
    queryKey: ["ml", "predictions", selected],
    enabled: Boolean(selected),
    queryFn: ({ signal }) =>
      apiFetch<PredictionRow[]>(`/ml/predictions?model=${encodeURIComponent(selected)}`, {
        signal,
      }),
  });

  const eligibilityQuery = useQuery({
    queryKey: ["ml", "eligibility", selected],
    enabled: Boolean(selected),
    queryFn: ({ signal }) =>
      apiFetch<Eligibility>(`/ml/models/${encodeURIComponent(selected)}/eligibility`, { signal }),
  });

  const runAction = useAction<void, unknown>({
    actionKey: "ml-walk-forward",
    fn: (_input, ctx) =>
      apiFetch("/ml/runs", {
        method: "POST",
        body: { kind: "walk_forward" },
        idempotencyKey: ctx.idempotencyKey,
      }),
    invalidateKeys: [["ml", "leaderboard"]],
    onSuccess: () => setRunStatus("Walk-forward started."),
    onError: (err) => setRunStatus(err.message),
  });

  const modeAction = useAction<{ mode: "gating" | "shadow"; reason: string }, unknown>({
    actionKey: "ml-mode",
    fn: (input, ctx) =>
      apiFetch(`/ml/models/${encodeURIComponent(selected)}/mode`, {
        method: "PUT",
        body: input,
        idempotencyKey: ctx.idempotencyKey,
      }),
    invalidateKeys: [["config"], ["ml", "leaderboard"], ["ml", "eligibility", selected]],
    onError: (err) => setRunStatus(err.message),
  });

  const rows = leaderboardQuery.data ?? [];
  const modes = configQuery.data?.ml?.mode_per_model ?? {};
  const names = configQuery.data?.ml?.enabled_models ?? Object.keys(modes);
  const flags = driftQuery.data?.flags ?? [];
  const history = (historyQuery.data ?? [])
    .filter((row) => row.value != null)
    .map((row) => Number(row.value));
  const matrix = metricsQuery.data?.confusion;
  const calibration = metricsQuery.data?.calibration ?? [];

  const columns = useMemo<ColumnDef<LeaderboardRow, unknown>[]>(
    () => [
      {
        accessorKey: "model",
        header: "Model",
        cell: ({ row }) => (
          <Button variant="ghost" size="sm" onClick={() => setSelected(row.original.model)}>
            {row.original.model}
          </Button>
        ),
      },
      { accessorKey: "mode", header: "Mode" },
      { accessorKey: "accuracy", header: "Acc", cell: ({ getValue }) => num(getValue()) },
      { accessorKey: "precision", header: "Prec", cell: ({ getValue }) => num(getValue()) },
      { accessorKey: "recall", header: "Recall", cell: ({ getValue }) => num(getValue()) },
      { accessorKey: "f1", header: "F1", cell: ({ getValue }) => num(getValue()) },
      { accessorKey: "roc_auc", header: "AUC", cell: ({ getValue }) => num(getValue()) },
      { accessorKey: "brier", header: "Brier", cell: ({ getValue }) => num(getValue()) },
      { accessorKey: "n", header: "n" },
    ],
    [],
  );

  const predictionColumns = useMemo<ColumnDef<PredictionRow, unknown>[]>(
    () => [
      { accessorKey: "as_of", header: "Date" },
      { accessorKey: "symbol", header: "ETF" },
      { accessorKey: "label", header: "Label" },
      { accessorKey: "p_up", header: "P(up)", cell: ({ getValue }) => num(getValue()) },
      {
        id: "actual",
        header: "Actual",
        cell: ({ row }) =>
          row.original.outcome ? (row.original.outcome.actual_up ? "up" : "down") : "—",
      },
      {
        id: "correct",
        header: "Correct",
        cell: ({ row }) =>
          row.original.outcome?.correct == null ? "—" : row.original.outcome.correct ? "yes" : "no",
      },
      {
        id: "explain",
        header: "",
        cell: ({ row }) => (
          <Button
            size="sm"
            onClick={async () => {
              try {
                const body = await apiFetch<{
                  method?: string;
                  probabilities?: Record<string, number>;
                }>(`/ml/predictions/${encodeURIComponent(String(row.original.id))}/explain`);
                if (body.method === "state") {
                  const probs = body.probabilities || {};
                  setExplainText(
                    `Jev up ${num(probs.up)}, flat ${num(probs.flat)}, down ${num(probs.down)}.`,
                  );
                } else {
                  setExplainText("Feature contributions loaded.");
                }
              } catch (err) {
                setExplainText(err instanceof Error ? err.message : "Explain failed");
              }
            }}
          >
            Explain
          </Button>
        ),
      },
    ],
    [],
  );

  return (
    <div className="space-y-6">
      <PageHeader
        title="Model Lab"
        description="Walk-forward leaderboard. Models stay in shadow until they beat the baseline and you promote them."
        actions={
          <Button
            variant="primary"
            size="sm"
            loading={runAction.isPending}
            onClick={() => runAction.execute()}
          >
            Run walk-forward
          </Button>
        }
      />
      {runStatus && <p className="text-table text-text-muted">{runStatus}</p>}

      <QueryGate
        isPending={leaderboardQuery.isPending || configQuery.isPending}
        error={leaderboardQuery.error || configQuery.error}
        onRetry={() => {
          void leaderboardQuery.refetch();
          void configQuery.refetch();
        }}
        pendingLabel="Loading model lab"
      >
        <div className="flex flex-wrap gap-2">
          {names.map((name) => (
            <Button
              key={name}
              size="sm"
              variant={selected === name ? "primary" : "secondary"}
              aria-pressed={selected === name}
              onClick={() => setSelected(name)}
            >
              {name} · {modes[name] || "shadow"}
            </Button>
          ))}
        </div>

        {flags.length > 0 && (
          <p id="drift" className="text-table text-warn">
            {flags.map((flag) => `${flag.feature} PSI ${Number(flag.psi).toFixed(3)}`).join(". ")}
          </p>
        )}

        {rows.length === 0 ? (
          <EmptyState
            title="No walk-forward results yet"
            description="Run walk-forward to score enabled models."
          />
        ) : (
          <DataTable data={rows} columns={columns} caption="Walk-forward leaderboard" />
        )}

        {!selected ? (
          <EmptyState
            title="Select a model"
            description="Choose a model to see its rolling chart, confusion matrix, and calibration."
          />
        ) : (
          <div className="space-y-4">
            <section className="rounded-panel border border-border bg-panel p-4">
              <h2 className="text-section font-semibold text-text-heading">Promotion</h2>
              <p id="eligibility" className="mt-1 text-table text-text-muted">
                {eligibilityQuery.data
                  ? eligibilityQuery.data.eligible
                    ? `Eligible on ${eligibilityQuery.data.metric}.`
                    : (eligibilityQuery.data.reasons || []).join(". ")
                  : "Checking eligibility…"}
              </p>
              <div className="mt-3 flex gap-2">
                <Button
                  variant="primary"
                  size="sm"
                  disabled={!eligibilityQuery.data?.eligible}
                  onClick={() => setPromoteOpen(true)}
                >
                  Promote
                </Button>
                <Button
                  size="sm"
                  disabled={modes[selected] !== "gating"}
                  onClick={() =>
                    modeAction.execute({ mode: "shadow", reason: "demote from the lab" })
                  }
                >
                  Demote
                </Button>
              </div>
            </section>

            <section className="rounded-panel border border-border bg-panel p-4">
              <h2 className="text-section font-semibold text-text-heading">F1 history</h2>
              <div className="mt-2 flex gap-2">
                <Button
                  size="sm"
                  aria-pressed={chartScope === "live_30d"}
                  onClick={() => setChartScope("live_30d")}
                >
                  30d
                </Button>
                <Button
                  size="sm"
                  aria-pressed={chartScope === "live_90d"}
                  onClick={() => setChartScope("live_90d")}
                >
                  90d
                </Button>
              </div>
              {history.length >= 2 ? (
                <div className="mt-3">
                  <Sparkline data={history} ariaLabel="Rolling F1" width={320} height={64} />
                </div>
              ) : (
                <p className="mt-2 text-table text-text-muted">No live metrics yet.</p>
              )}
            </section>

            <Select
              label="Confusion scope"
              value={matrixScope}
              onValueChange={setMatrixScope}
              options={[
                { value: "walk_forward", label: "Walk-forward" },
                { value: "live_30d", label: "Live 30d" },
                { value: "live_90d", label: "Live 90d" },
                { value: "live_all", label: "Live all" },
              ]}
            />

            {matrix ? (
              <ConfusionMatrix
                title="Confusion"
                tn={matrix[0]?.[0] ?? 0}
                fp={matrix[0]?.[1] ?? 0}
                fn={matrix[1]?.[0] ?? 0}
                tp={matrix[1]?.[1] ?? 0}
              />
            ) : (
              <EmptyState
                title="No confusion matrix"
                description="No confusion matrix for this scope."
              />
            )}

            {calibration.length > 0 ? (
              <CalibrationCurve
                title="Calibration"
                bins={calibration.map((bin) => ({
                  predicted: bin.mean_predicted,
                  observed: bin.fraction_positive,
                  count: bin.count,
                }))}
              />
            ) : (
              <EmptyState title="No calibration" description="No calibration for this scope." />
            )}

            <h2 className="text-section font-semibold text-text-heading">Predictions</h2>
            {(predictionsQuery.data ?? []).length === 0 ? (
              <EmptyState
                title="No predictions yet"
                description="Shadow predictions appear after a live window."
              />
            ) : (
              <DataTable
                data={predictionsQuery.data ?? []}
                columns={predictionColumns}
                caption="Predictions"
              />
            )}
            {explainText && <p className="text-table text-text-primary">{explainText}</p>}
          </div>
        )}
      </QueryGate>

      <ConfirmDialog
        open={promoteOpen}
        onOpenChange={setPromoteOpen}
        title={`Promote ${selected} to gating`}
        description="Gating models can skip a planned buy. Promote only after walk-forward beats the baseline."
        confirmLabel="Promote"
        tone="warn"
        isPending={modeAction.isPending}
        error={modeAction.error}
        onConfirm={() => {
          modeAction.execute({ mode: "gating", reason: "promote from the lab" });
          setPromoteOpen(false);
        }}
      />
    </div>
  );
}
