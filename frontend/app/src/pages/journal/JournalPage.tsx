import { useQuery } from "@tanstack/react-query";
import type { ColumnDef } from "@tanstack/react-table";
import { useCallback, useMemo, useState } from "react";
import { apiFetch } from "../../api/client";
import { useAction } from "../../api/useAction";
import { Badge, Button, DataTable, EmptyState } from "../../design-system";
import { PageHeader, QueryGate } from "../page-kit";

interface DecisionRow {
  id: string;
  trading_date: string;
  verdict: string;
  reasons?: { code: string }[];
  replay_status?: string;
}

export function JournalPage() {
  const [replayById, setReplayById] = useState<Record<string, string>>({});

  const decisionsQuery = useQuery({
    queryKey: ["decisions"],
    queryFn: ({ signal }) => apiFetch<DecisionRow[]>("/decisions", { signal }),
  });

  const replayAction = useAction<string, { status: string }>({
    actionKey: "decision-replay",
    fn: (id, ctx) =>
      apiFetch<{ status: string }>(`/decisions/${encodeURIComponent(id)}/replay`, {
        method: "POST",
        idempotencyKey: ctx.idempotencyKey,
      }),
    invalidateKeys: [["decisions"]],
  });

  const executeReplay = replayAction.execute;
  const runReplay = useCallback(
    async (id: string) => {
      setReplayById((prev) => ({ ...prev, [id]: "…" }));
      const outcome = await executeReplay(id);
      setReplayById((prev) => ({ ...prev, [id]: outcome?.status ?? "failed" }));
    },
    [executeReplay],
  );

  const columns = useMemo<ColumnDef<DecisionRow, unknown>[]>(
    () => [
      { accessorKey: "trading_date", header: "Date" },
      {
        accessorKey: "verdict",
        header: "Verdict",
        cell: ({ getValue }) => {
          const verdict = String(getValue() ?? "");
          const tone = verdict === "BUY" ? "up" : verdict === "SKIP" ? "warn" : "neutral";
          return <Badge tone={tone}>{verdict}</Badge>;
        },
      },
      {
        id: "reasons",
        header: "Reasons",
        cell: ({ row }) =>
          (row.original.reasons || []).map((reason) => reason.code).join(", ") || "—",
      },
      {
        id: "replay",
        header: "Replay",
        cell: ({ row }) => replayById[row.original.id] ?? row.original.replay_status ?? "—",
      },
      {
        id: "action",
        header: "",
        cell: ({ row }) => (
          <Button size="sm" onClick={() => void runReplay(row.original.id)}>
            Replay
          </Button>
        ),
      },
    ],
    [replayById, runReplay],
  );

  const rows = decisionsQuery.data ?? [];

  return (
    <div className="space-y-5">
      <PageHeader
        title="Decision Journal"
        description="One audited dip decision per trading day. Replay reconstructs the verdict from the stored snapshot."
      />
      <QueryGate
        isPending={decisionsQuery.isPending}
        error={decisionsQuery.error}
        onRetry={() => void decisionsQuery.refetch()}
        pendingLabel="Loading decisions"
      >
        {rows.length === 0 ? (
          <EmptyState
            title="No decisions yet"
            description="Activate a plan and run the decision window."
          />
        ) : (
          <DataTable data={rows} columns={columns} caption="SIP decisions" />
        )}
      </QueryGate>
    </div>
  );
}
