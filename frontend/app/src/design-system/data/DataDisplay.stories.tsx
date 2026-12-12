import type { Meta, StoryObj } from "@storybook/react-vite";
import type { ColumnDef } from "@tanstack/react-table";
import { useMemo, useState } from "react";
import { formatInr, formatPaise, formatPercent, formatSignedDelta } from "../../lib/format";
import {
  generateScreenerRows,
  SAMPLE_CONFIG_DIFF,
  SAMPLE_TIMELINE_EVENTS,
  type ScreenerEtfRow,
} from "../../pages/gallery/fixtures";
import { Badge } from "../primitives/Badge";
import {
  CodeBlock,
  DataTable,
  DiffViewer,
  FilterBar,
  KeyValueList,
  StatCard,
  Timeline,
} from "./index";

const meta: Meta = {
  title: "Design System/Data Display",
};

export default meta;
type Story = StoryObj;

export const StatCards: Story = {
  render: () => (
    <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
      <StatCard
        label="Portfolio Value"
        value={formatInr("278100.50")}
        delta="7.21"
        subtitle="vs baseline monthly SIP"
        sparkline={[240, 248, 244, 255, 268, 278]}
      />
      <StatCard
        label="Carry-Forward Pool"
        value={formatInr("4500")}
        delta="0.00"
        subtitle="3 skipped sessions"
      />
      <StatCard label="Loading Card" value="" isLoading />
    </div>
  ),
};

const COLUMNS: ColumnDef<ScreenerEtfRow, unknown>[] = [
  { accessorKey: "symbol", header: "Symbol" },
  { accessorKey: "category", header: "Category" },
  {
    accessorKey: "ltpPaise",
    header: "LTP",
    meta: { numeric: true },
    cell: ({ getValue }) => formatPaise(getValue<number>()),
  },
  {
    accessorKey: "dayChangePct",
    header: "1D %",
    meta: { numeric: true },
    cell: ({ getValue }) => {
      const delta = formatSignedDelta(getValue<number>(), 2);
      return (
        <span
          className={
            delta.direction === "up"
              ? "text-up"
              : delta.direction === "down"
                ? "text-down"
                : "text-text-muted"
          }
        >
          <span aria-hidden="true">{delta.text}</span>
          <span className="sr-only">{delta.ariaLabel}</span>
        </span>
      );
    },
  },
  {
    accessorKey: "terPct",
    header: "TER",
    meta: { numeric: true },
    cell: ({ getValue }) => formatPercent(getValue<number>()),
  },
  {
    accessorKey: "signal",
    header: "Signal",
    cell: ({ getValue }) => {
      const s = getValue<ScreenerEtfRow["signal"]>();
      return <Badge tone={s === "BUY" ? "up" : s === "SKIP" ? "warn" : "neutral"}>{s}</Badge>;
    },
  },
];

function InteractiveTableDemo() {
  const allRows = useMemo(() => generateScreenerRows(500), []);
  const [search, setSearch] = useState("");
  const [category, setCategory] = useState("ALL");

  const filtered = useMemo(
    () =>
      allRows.filter((row) => {
        const matchCat = category === "ALL" || row.category === category;
        const matchSearch =
          !search ||
          row.symbol.toLowerCase().includes(search.toLowerCase()) ||
          row.name.toLowerCase().includes(search.toLowerCase());
        return matchCat && matchSearch;
      }),
    [allRows, category, search],
  );

  return (
    <div className="space-y-3">
      <FilterBar
        search={search}
        onSearchChange={setSearch}
        searchPlaceholder="Filter ETFs..."
        chips={[
          { id: "ALL", label: "All", active: category === "ALL" },
          { id: "Equity", label: "Equity", active: category === "Equity" },
          { id: "Gold", label: "Gold", active: category === "Gold" },
          { id: "Debt", label: "Debt", active: category === "Debt" },
        ]}
        onToggleChip={(id) => setCategory(id)}
        onReset={() => {
          setSearch("");
          setCategory("ALL");
        }}
      />
      <DataTable
        data={filtered}
        columns={COLUMNS}
        exportFilename="screener-story.csv"
        maxHeight={320}
      />
    </div>
  );
}

export const VirtualisedDataTable: Story = {
  render: () => <InteractiveTableDemo />,
};

export const TableStates: Story = {
  render: () => (
    <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
      <DataTable data={[]} columns={COLUMNS} isLoading />
      <DataTable data={[]} columns={COLUMNS} emptyTitle="No ETFs match your filter" />
    </div>
  ),
};

export const MetadataTimelineAndDiff: Story = {
  render: () => (
    <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
      <div className="space-y-4">
        <KeyValueList
          items={[
            { label: "Broker Adapter", value: "PaperBroker" },
            { label: "Config Version", value: "v14 (sha256:8f2a...)" },
            { label: "Idempotency Key", value: "plan-1:2026-12-11", tone: "up" },
          ]}
        />
        <Timeline events={SAMPLE_TIMELINE_EVENTS} />
      </div>
      <div className="space-y-4">
        <DiffViewer entries={SAMPLE_CONFIG_DIFF} />
        <CodeBlock
          code={JSON.stringify(
            { symbol: "NIFTYBEES", qty: 11, limit_paise: 26845, mode: "PAPER" },
            null,
            2,
          )}
        />
      </div>
    </div>
  ),
};
