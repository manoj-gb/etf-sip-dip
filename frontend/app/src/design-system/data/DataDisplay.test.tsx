import type { ColumnDef } from "@tanstack/react-table";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { ThemeProvider } from "../ThemeProvider";
import { buildCsv, DataTable } from "./DataTable";
import { CodeBlock, DiffViewer } from "./DiffViewer";
import { FilterBar } from "./FilterBar";
import { KeyValueList } from "./KeyValueList";
import { StatCard } from "./StatCard";
import { Timeline } from "./Timeline";

interface RowItem {
  symbol: string;
  category: string;
  aum: number;
}

const COLUMNS: ColumnDef<RowItem>[] = [
  { accessorKey: "symbol", header: "Symbol" },
  { accessorKey: "category", header: "Category" },
  { accessorKey: "aum", header: "AUM (Cr)" },
];

const ROWS: RowItem[] = [
  { symbol: "SMALL250", category: "Smallcap", aum: 1200 },
  { symbol: "NIFTYBEES", category: "Largecap", aum: 35000 },
  { symbol: "MID150BEES", category: "Midcap", aum: 4800 },
];

describe("Data display components", () => {
  it("DataTable sorts columns, toggles column visibility, and builds RFC-4180 CSV", async () => {
    const user = userEvent.setup();
    render(
      <ThemeProvider>
        <DataTable
          data={ROWS}
          columns={COLUMNS}
          caption="ETF screener sample"
          exportFilename="etfs.csv"
        />
      </ThemeProvider>,
    );

    // Sort by Symbol ascending
    const symbolHeader = screen.getByRole("button", { name: /Symbol/i });
    await user.click(symbolHeader);
    expect(symbolHeader.closest("th")).toHaveAttribute("aria-sort", "ascending");

    // Toggle Category column off via column picker
    await user.click(screen.getByRole("button", { name: /Columns/i }));
    await user.click(screen.getByRole("checkbox", { name: "Category" }));
    expect(screen.queryByRole("columnheader", { name: /Category/i })).not.toBeInTheDocument();

    // CSV escaping check
    const csv = buildCsv(["Symbol", "Note"], [["NIFTYBEES", 'Low "cost", liquid']]);
    expect(csv).toBe('Symbol,Note\nNIFTYBEES,"Low ""cost"", liquid"');
  });

  it("DataTable renders loading, empty, and error states cleanly", () => {
    const { rerender } = render(
      <ThemeProvider>
        <DataTable data={[]} columns={COLUMNS} isLoading />
      </ThemeProvider>,
    );
    expect(screen.getByLabelText(/Loading table/i)).toHaveAttribute("aria-busy", "true");

    rerender(
      <ThemeProvider>
        <DataTable data={[]} columns={COLUMNS} emptyTitle="No ETFs match filters" />
      </ThemeProvider>,
    );
    expect(screen.getByText("No ETFs match filters")).toBeInTheDocument();

    rerender(
      <ThemeProvider>
        <DataTable data={[]} columns={COLUMNS} error="Screener failed" correlationId="corr-9" />
      </ThemeProvider>,
    );
    expect(screen.getByText("Screener failed")).toBeInTheDocument();
    expect(screen.getByText(/corr-9/)).toBeInTheDocument();
  });

  it("StatCard, FilterBar, KeyValueList, Timeline, DiffViewer, and CodeBlock render properly", async () => {
    const user = userEvent.setup();
    const onToggleChip = vi.fn();
    const onReset = vi.fn();

    render(
      <ThemeProvider>
        <div>
          <StatCard
            label="Portfolio Value"
            value="Rs 1.4 Cr"
            delta="14.82"
            sparkline={[10, 12, 11, 15]}
          />
          <FilterBar
            search=""
            onSearchChange={vi.fn()}
            chips={[
              { id: "large", label: "Largecap", active: true },
              { id: "small", label: "Smallcap", active: false },
            ]}
            onToggleChip={onToggleChip}
            onReset={onReset}
          />
          <KeyValueList items={[{ label: "Expense Ratio", value: "0.04%" }]} />
          <Timeline
            events={[
              {
                id: "e1",
                timestamp: "2026-11-12T09:30:00Z",
                title: "Order filled",
                detail: "NIFTYBEES 5 units",
                tone: "up",
              },
            ]}
          />
          <DiffViewer
            entries={[
              { path: "sip.monthly_budget_inr", before: "30000", after: "40000" },
              { path: "dip_rules.min_drop_pct", before: "0.5", after: "0.5" },
            ]}
          />
          <CodeBlock code='{"mode":"paper"}' language="json" />
        </div>
      </ThemeProvider>,
    );

    expect(screen.getByText("Rs 1.4 Cr")).toBeInTheDocument();
    expect(screen.getByText("▲ +14.82%")).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: "Smallcap" }));
    expect(onToggleChip).toHaveBeenCalledWith("small");

    await user.click(screen.getByRole("button", { name: /Reset/i }));
    expect(onReset).toHaveBeenCalledTimes(1);

    expect(screen.getByText("Expense Ratio")).toBeInTheDocument();
    expect(screen.getByText("Order filled")).toBeInTheDocument();
    expect(screen.getByText("- 30000")).toBeInTheDocument();
    expect(screen.getByText("+ 40000")).toBeInTheDocument();
    expect(screen.getByText('{"mode":"paper"}')).toBeInTheDocument();
  });
});
