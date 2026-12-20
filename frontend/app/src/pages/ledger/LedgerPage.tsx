import { useQuery } from "@tanstack/react-query";
import type { ColumnDef } from "@tanstack/react-table";
import { Badge, DataTable, EmptyState, StatCard } from "../../design-system";
import { apiFetch } from "../../api/client";
import { formatIstDateTime } from "../../lib/format";
import { moneyText, PageHeader, QueryGate } from "../page-kit";

interface CashLedger {
  balanced: boolean;
  carry_inr: number;
  entries: CashEntry[];
}

interface CashEntry {
  ts: string;
  type: string;
  symbol?: string | null;
  amount_inr: number;
  balance_after_inr: number;
}

interface HoldingRow {
  symbol: string;
  qty: number;
  avg_cost: number;
  invested_inr: number;
  market_value_inr: number;
  unrealised_inr: number;
}

interface OrderRow {
  symbol: string;
  qty: number;
  status: string;
  spend_inr: number;
}

const HOLDING_COLS: ColumnDef<HoldingRow, unknown>[] = [
  { accessorKey: "symbol", header: "Symbol" },
  { accessorKey: "qty", header: "Qty" },
  { accessorKey: "avg_cost", header: "Avg cost", cell: ({ getValue }) => moneyText(getValue()) },
  {
    accessorKey: "invested_inr",
    header: "Invested",
    cell: ({ getValue }) => moneyText(getValue()),
  },
  {
    accessorKey: "market_value_inr",
    header: "Market value",
    cell: ({ getValue }) => moneyText(getValue()),
  },
  {
    accessorKey: "unrealised_inr",
    header: "Unrealised",
    cell: ({ getValue }) => moneyText(getValue()),
  },
];

const ORDER_COLS: ColumnDef<OrderRow, unknown>[] = [
  { accessorKey: "symbol", header: "Symbol" },
  { accessorKey: "qty", header: "Qty" },
  { accessorKey: "status", header: "Status" },
  { accessorKey: "spend_inr", header: "Spend", cell: ({ getValue }) => moneyText(getValue()) },
];

const CASH_COLS: ColumnDef<CashEntry, unknown>[] = [
  {
    accessorKey: "ts",
    header: "Time",
    cell: ({ getValue }) => formatIstDateTime(String(getValue() ?? "")),
  },
  { accessorKey: "type", header: "Type" },
  { accessorKey: "symbol", header: "Symbol" },
  { accessorKey: "amount_inr", header: "Amount", cell: ({ getValue }) => moneyText(getValue()) },
  {
    accessorKey: "balance_after_inr",
    header: "Balance",
    cell: ({ getValue }) => moneyText(getValue()),
  },
];

export function LedgerPage() {
  const cashQuery = useQuery({
    queryKey: ["ledger", "cash"],
    queryFn: ({ signal }) => apiFetch<CashLedger>("/ledger/cash", { signal }),
  });
  const holdingsQuery = useQuery({
    queryKey: ["holdings"],
    queryFn: ({ signal }) => apiFetch<HoldingRow[]>("/holdings", { signal }),
  });
  const ordersQuery = useQuery({
    queryKey: ["orders"],
    queryFn: ({ signal }) => apiFetch<OrderRow[]>("/orders", { signal }),
  });

  const pending = cashQuery.isPending || holdingsQuery.isPending || ordersQuery.isPending;
  const error = cashQuery.error || holdingsQuery.error || ordersQuery.error;

  const cash = cashQuery.data;
  const holdings = holdingsQuery.data ?? [];
  const orders = ordersQuery.data ?? [];

  return (
    <div className="space-y-6">
      <PageHeader
        title="Ledger"
        description="Paper cash, holdings, and orders. CSV exports stream the audited tables."
        actions={
          <p className="flex flex-wrap gap-3 text-table">
            <a
              className="text-accent-text hover:underline"
              href="/api/v1/ledger/export.csv?table=orders"
            >
              Orders CSV
            </a>
            <a
              className="text-accent-text hover:underline"
              href="/api/v1/ledger/export.csv?table=fills"
            >
              Fills CSV
            </a>
            <a
              className="text-accent-text hover:underline"
              href="/api/v1/ledger/export.csv?table=cash"
            >
              Cash CSV
            </a>
          </p>
        }
      />

      <QueryGate
        isPending={pending}
        error={error}
        onRetry={() => {
          void cashQuery.refetch();
          void holdingsQuery.refetch();
          void ordersQuery.refetch();
        }}
        pendingLabel="Loading ledger"
      >
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <StatCard label="Carry" value={moneyText(cash?.carry_inr)} />
          <StatCard
            label="Invariant"
            value={cash?.balanced ? "Holds" : "Broken"}
            subtitle={cash?.balanced ? "Cash book balances" : "Investigate before the next window"}
          />
        </div>
        {!cash?.balanced && <Badge tone="down">Cash invariant broken</Badge>}

        <section className="space-y-2">
          <h2 className="text-section font-semibold text-text-heading">Holdings</h2>
          {holdings.length === 0 ? (
            <EmptyState
              title="Nothing here yet"
              description="Fills from buy days appear as lots and holdings."
            />
          ) : (
            <DataTable data={holdings} columns={HOLDING_COLS} caption="Holdings" />
          )}
        </section>

        <section className="space-y-2">
          <h2 className="text-section font-semibold text-text-heading">Orders</h2>
          {orders.length === 0 ? (
            <EmptyState
              title="Nothing here yet"
              description="Orders are written when a BUY decision is executed."
            />
          ) : (
            <DataTable data={orders} columns={ORDER_COLS} caption="Orders" />
          )}
        </section>

        <section className="space-y-2">
          <h2 className="text-section font-semibold text-text-heading">Cash</h2>
          {(cash?.entries ?? []).length === 0 ? (
            <EmptyState
              title="Nothing here yet"
              description="Carry and deployments post to the cash book."
            />
          ) : (
            <DataTable data={cash?.entries ?? []} columns={CASH_COLS} caption="Cash ledger" />
          )}
        </section>
      </QueryGate>
    </div>
  );
}
