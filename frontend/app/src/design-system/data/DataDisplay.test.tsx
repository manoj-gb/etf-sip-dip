import type { ColumnDef } from "@tanstack/react-table";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { formatPaise } from "../../lib/format";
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

  it("exports formatted cell values so LTP CSV matches the displayed rupee amount", async () => {
    const user = userEvent.setup();
    const blobs: Blob[] = [];
    vi.spyOn(URL, "createObjectURL").mockImplementation((blob) => {
      blobs.push(blob as Blob);
      return "blob:csv";
    });
    vi.spyOn(URL, "revokeObjectURL").mockImplementation(() => {});
    vi.spyOn(HTMLAnchorElement.prototype, "click").mockImplementation(() => {});

    render(
      <ThemeProvider>
        <DataTable
          data={[{ symbol: "NIFTYBEES", ltpPaise: 26845 }]}
          columns={[
            { accessorKey: "symbol", header: "Symbol" },
            {
              accessorKey: "ltpPaise",
              header: "LTP",
              cell: ({ getValue }) => formatPaise(getValue<number>()),
            },
          ]}
          exportFilename="etfs.csv"
        />
      </ThemeProvider>,
    );

    await user.click(screen.getByRole("button", { name: "CSV" }));
    const csv = await blobs[0]!.text();
    expect(csv).toContain(formatPaise(26845));
    expect(csv).not.toMatch(/(^|,)26845(,|$)/m);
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

  it("DataTable supports keyboard navigation (ArrowDown/ArrowUp/Home/End/Enter) and Escape closes column picker", async () => {
    const user = userEvent.setup();
    const onRowSelect = vi.fn();
    render(
      <ThemeProvider>
        <DataTable data={ROWS} columns={COLUMNS} onRowSelect={onRowSelect} />
      </ThemeProvider>,
    );

    const dataRows = screen.getAllByRole("row").slice(1);
    dataRows[0].focus();
    expect(dataRows[0]).toHaveFocus();

    await user.keyboard("{ArrowDown}");
    expect(dataRows[1]).toHaveFocus();

    await user.keyboard("{End}");
    expect(dataRows[2]).toHaveFocus();

    await user.keyboard("{Home}");
    expect(dataRows[0]).toHaveFocus();

    await user.keyboard("{ArrowDown}{Enter}");
    expect(onRowSelect).toHaveBeenCalledWith(ROWS[1]);

    // Escape closes column picker and returns focus to Columns button
    const colsBtn = screen.getByRole("button", { name: /Columns/i });
    await user.click(colsBtn);
    const checkbox = screen.getByRole("checkbox", { name: "Category" });
    checkbox.focus();
    await user.keyboard("{Escape}");
    expect(screen.queryByRole("group", { name: "Toggle columns" })).not.toBeInTheDocument();
    expect(colsBtn).toHaveFocus();
  });

  it("FilterBar clears search on Escape and moves chip focus with ArrowLeft/ArrowRight", async () => {
    const user = userEvent.setup();
    const onSearchChange = vi.fn();
    render(
      <ThemeProvider>
        <FilterBar
          search="NIFTY"
          onSearchChange={onSearchChange}
          chips={[
            { id: "large", label: "Largecap", active: true },
            { id: "mid", label: "Midcap", active: false },
            { id: "small", label: "Smallcap", active: false },
          ]}
          onToggleChip={vi.fn()}
        />
      </ThemeProvider>,
    );

    const searchInput = screen.getByRole("searchbox");
    searchInput.focus();
    await user.keyboard("{Escape}");
    expect(onSearchChange).toHaveBeenCalledWith("");

    const largeChip = screen.getByRole("button", { name: "Largecap" });
    const midChip = screen.getByRole("button", { name: "Midcap" });
    const smallChip = screen.getByRole("button", { name: "Smallcap" });
    largeChip.focus();
    await user.keyboard("{ArrowRight}");
    expect(midChip).toHaveFocus();
    await user.keyboard("{End}");
    expect(smallChip).toHaveFocus();
    await user.keyboard("{ArrowLeft}");
    expect(midChip).toHaveFocus();
  });
});
