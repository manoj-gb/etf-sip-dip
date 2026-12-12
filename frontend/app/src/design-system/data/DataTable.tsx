import {
  flexRender,
  getCoreRowModel,
  getSortedRowModel,
  useReactTable,
  type ColumnDef,
  type SortingState,
  type VisibilityState,
} from "@tanstack/react-table";
import { useVirtualizer } from "@tanstack/react-virtual";
import { ArrowDown, ArrowUp, ArrowUpDown, Columns3, Download, Loader2 } from "lucide-react";
import { useRef, useState, type KeyboardEvent } from "react";
import { EmptyState, ErrorState, Skeleton } from "../primitives/States";
import { useTheme } from "../ThemeProvider";

export interface DataTableProps<TData> {
  data: readonly TData[];
  columns: ColumnDef<TData, unknown>[];
  caption?: string;
  maxHeight?: number;
  isLoading?: boolean;
  isUpdating?: boolean;
  error?: string | null;
  correlationId?: string | null;
  onRetry?: () => void;
  onRowSelect?: (row: TData) => void;
  emptyTitle?: string;
  emptyDescription?: string;
  exportFilename?: string;
}

function escapeCsvCell(value: unknown): string {
  const str = value === null || value === undefined ? "" : String(value);
  if (/[",\n\r]/.test(str)) {
    return `"${str.replace(/"/g, '""')}"`;
  }
  return str;
}

export function buildCsv(
  headers: readonly string[],
  rows: readonly (readonly unknown[])[],
): string {
  const lines = [
    headers.map(escapeCsvCell).join(","),
    ...rows.map((row) => row.map(escapeCsvCell).join(",")),
  ];
  return lines.join("\n");
}

function triggerCsvDownload(filename: string, csv: string) {
  const blob = new Blob([csv], { type: "text/csv;charset=utf-8;" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  link.click();
  URL.revokeObjectURL(url);
}

/**
 * Financial DataTable built on TanStack Table + TanStack Virtual.
 * Supports 5,000+ rows, sorting with aria-sort, sticky header + sticky first column,
 * column visibility picker, RFC-4180 CSV export, and 32px/40px density.
 */
export function DataTable<TData>({
  data,
  columns,
  caption,
  maxHeight = 420,
  isLoading = false,
  isUpdating = false,
  error = null,
  correlationId,
  onRetry,
  onRowSelect,
  emptyTitle = "No rows to display",
  emptyDescription = "Adjust filters or check back once data refreshes.",
  exportFilename,
}: DataTableProps<TData>) {
  const { density } = useTheme();
  const [sorting, setSorting] = useState<SortingState>([]);
  const [columnVisibility, setColumnVisibility] = useState<VisibilityState>({});
  const [pickerOpen, setPickerOpen] = useState(false);
  const [activeRowIndex, setActiveRowIndex] = useState(0);
  const scrollContainerRef = useRef<HTMLDivElement>(null);
  const columnsBtnRef = useRef<HTMLButtonElement>(null);
  const rowRefs = useRef<Map<number, HTMLTableRowElement>>(new Map());
  const focusGenerationRef = useRef(0);

  // eslint-disable-next-line react-hooks/incompatible-library
  const table = useReactTable({
    data: data as TData[],
    columns,
    state: { sorting, columnVisibility },
    onSortingChange: setSorting,
    onColumnVisibilityChange: setColumnVisibility,
    getCoreRowModel: getCoreRowModel(),
    getSortedRowModel: getSortedRowModel(),
  });

  const rows = table.getRowModel().rows;
  const rowHeight = density === "comfortable" ? 40 : 32;

  const rowVirtualizer = useVirtualizer({
    count: rows.length,
    getScrollElement: () => scrollContainerRef.current,
    estimateSize: () => rowHeight,
    overscan: 12,
  });

  const handleExport = () => {
    const visibleCols = table.getVisibleLeafColumns();
    const headers = visibleCols.map((col) =>
      typeof col.columnDef.header === "string" ? col.columnDef.header : col.id,
    );
    const matrix = rows.map((row) =>
      visibleCols.map((col) => {
        const cell = row.getAllCells().find((item) => item.column.id === col.id);
        const renderer = col.columnDef.cell;
        if (cell && typeof renderer === "function") {
          const rendered = renderer(cell.getContext());
          if (
            typeof rendered === "string" ||
            typeof rendered === "number" ||
            typeof rendered === "boolean"
          ) {
            return rendered;
          }
        }
        return row.getValue(col.id);
      }),
    );
    triggerCsvDownload(exportFilename ?? "export.csv", buildCsv(headers, matrix));
  };

  if (isLoading) {
    return (
      <div className="rounded-panel border border-border bg-panel p-4">
        <Skeleton lines={6} label="Loading table" />
      </div>
    );
  }

  if (error) {
    return (
      <div className="rounded-panel border border-border bg-panel">
        <ErrorState message={error} correlationId={correlationId} onRetry={onRetry} />
      </div>
    );
  }

  const virtualItems = rowVirtualizer.getVirtualItems();
  const useVirtual = virtualItems.length > 0;
  const paddingTop = useVirtual ? virtualItems[0].start : 0;
  const paddingBottom = useVirtual
    ? Math.max(0, rowVirtualizer.getTotalSize() - virtualItems[virtualItems.length - 1].end)
    : 0;
  const renderedItems = useVirtual
    ? virtualItems.map((vItem) => ({ row: rows[vItem.index], index: vItem.index }))
    : rows.slice(0, 50).map((row, index) => ({ row, index }));

  const clampedActive = rows.length > 0 ? Math.min(activeRowIndex, rows.length - 1) : 0;

  const focusRowAt = (nextIndex: number) => {
    if (rows.length === 0) return;
    const bounded = Math.max(0, Math.min(nextIndex, rows.length - 1));
    setActiveRowIndex(bounded);
    if (useVirtual) {
      rowVirtualizer.scrollToIndex(bounded, { align: "auto" });
    }
    const generation = ++focusGenerationRef.current;
    const focusTarget = (attempt = 0) => {
      if (generation !== focusGenerationRef.current) return;
      const row = rowRefs.current.get(bounded);
      if (row) {
        row.focus();
        return;
      }
      if (attempt < 12 && typeof requestAnimationFrame !== "undefined") {
        requestAnimationFrame(() => focusTarget(attempt + 1));
      }
    };
    focusTarget();
  };

  const handleRowKeyDown = (
    index: number,
    rowData: TData,
    event: KeyboardEvent<HTMLTableRowElement>,
  ) => {
    if (event.key === "ArrowDown") {
      event.preventDefault();
      focusRowAt(index + 1);
    } else if (event.key === "ArrowUp") {
      event.preventDefault();
      focusRowAt(index - 1);
    } else if (event.key === "Home") {
      event.preventDefault();
      focusRowAt(0);
    } else if (event.key === "End") {
      event.preventDefault();
      focusRowAt(rows.length - 1);
    } else if ((event.key === "Enter" || event.key === " ") && onRowSelect) {
      event.preventDefault();
      onRowSelect(rowData);
    }
  };

  return (
    <div className="overflow-hidden rounded-panel border border-border bg-panel">
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-border px-3 py-2">
        <div className="flex items-center gap-2">
          {caption && <span className="text-table font-semibold text-text-heading">{caption}</span>}
          <span className="tabular-nums-mono text-label text-text-muted">
            {rows.length.toLocaleString("en-IN")} rows
          </span>
          {isUpdating && (
            <span
              role="status"
              className="inline-flex items-center gap-1 rounded-control border border-info/50 bg-raised px-2 py-0.5 text-label text-info"
            >
              <Loader2 className="h-3 w-3 animate-spin" aria-hidden="true" />
              Updating...
            </span>
          )}
        </div>

        <div className="relative flex items-center gap-2">
          <button
            ref={columnsBtnRef}
            type="button"
            aria-expanded={pickerOpen}
            onClick={() => setPickerOpen((prev) => !prev)}
            className="inline-flex items-center gap-1.5 rounded-control border border-border bg-raised px-2.5 py-1 text-label font-medium text-text-primary hover:border-border-strong hover:text-text-heading"
          >
            <Columns3 className="h-3.5 w-3.5" aria-hidden="true" />
            Columns
          </button>

          {exportFilename && (
            <button
              type="button"
              onClick={handleExport}
              className="inline-flex items-center gap-1.5 rounded-control border border-border bg-raised px-2.5 py-1 text-label font-medium text-text-primary hover:border-border-strong hover:text-text-heading"
            >
              <Download className="h-3.5 w-3.5" aria-hidden="true" />
              CSV
            </button>
          )}

          {pickerOpen && (
            <div
              role="group"
              aria-label="Toggle columns"
              onKeyDown={(e) => {
                if (e.key === "Escape") {
                  e.preventDefault();
                  setPickerOpen(false);
                  columnsBtnRef.current?.focus();
                }
              }}
              className="absolute right-0 top-9 z-30 min-w-[180px] rounded-panel border border-border-strong bg-panel p-2 shadow-xl"
            >
              {table.getAllLeafColumns().map((col) => {
                const label =
                  typeof col.columnDef.header === "string" ? col.columnDef.header : col.id;
                return (
                  <label
                    key={col.id}
                    className="flex cursor-pointer items-center gap-2 rounded-control px-2 py-1 text-table text-text-primary hover:bg-raised"
                  >
                    <input
                      type="checkbox"
                      checked={col.getIsVisible()}
                      onChange={col.getToggleVisibilityHandler()}
                      className="accent-accent"
                    />
                    <span>{label}</span>
                  </label>
                );
              })}
            </div>
          )}
        </div>
      </div>

      {rows.length === 0 ? (
        <EmptyState title={emptyTitle} description={emptyDescription} />
      ) : (
        <div
          ref={scrollContainerRef}
          tabIndex={0}
          style={{ maxHeight }}
          className={`overflow-auto transition-opacity ${isUpdating ? "opacity-60" : "opacity-100"}`}
        >
          <table className="w-full border-collapse text-left text-table">
            {caption && <caption className="sr-only">{caption}</caption>}
            <thead className="sticky top-0 z-20 bg-raised">
              {table.getHeaderGroups().map((headerGroup) => (
                <tr key={headerGroup.id} className="border-b border-border">
                  {headerGroup.headers.map((header, idx) => {
                    const sorted = header.column.getIsSorted();
                    const ariaSort =
                      sorted === "asc" ? "ascending" : sorted === "desc" ? "descending" : "none";
                    return (
                      <th
                        key={header.id}
                        scope="col"
                        aria-sort={header.column.getCanSort() ? ariaSort : undefined}
                        className={`px-3 py-2 text-label font-medium uppercase tracking-wide whitespace-nowrap text-text-muted ${
                          idx === 0 ? "sticky left-0 z-30 bg-raised" : ""
                        }`}
                      >
                        {header.isPlaceholder ? null : header.column.getCanSort() ? (
                          <button
                            type="button"
                            onClick={header.column.getToggleSortingHandler()}
                            className="inline-flex items-center gap-1 hover:text-text-heading"
                          >
                            {flexRender(header.column.columnDef.header, header.getContext())}
                            {sorted === "asc" ? (
                              <ArrowUp className="h-3 w-3 text-accent-text" aria-hidden="true" />
                            ) : sorted === "desc" ? (
                              <ArrowDown className="h-3 w-3 text-accent-text" aria-hidden="true" />
                            ) : (
                              <ArrowUpDown className="h-3 w-3 opacity-50" aria-hidden="true" />
                            )}
                          </button>
                        ) : (
                          flexRender(header.column.columnDef.header, header.getContext())
                        )}
                      </th>
                    );
                  })}
                </tr>
              ))}
            </thead>
            <tbody className="divide-y divide-border">
              {paddingTop > 0 && (
                <tr aria-hidden="true">
                  <td style={{ height: paddingTop }} colSpan={columns.length} />
                </tr>
              )}
              {renderedItems.map(({ row, index }) => (
                <tr
                  key={row.id}
                  ref={(el) => {
                    if (el) {
                      rowRefs.current.set(index, el);
                    } else {
                      rowRefs.current.delete(index);
                    }
                  }}
                  tabIndex={index === clampedActive ? 0 : -1}
                  data-row-index={index}
                  onFocus={() => setActiveRowIndex(index)}
                  onClick={() => {
                    setActiveRowIndex(index);
                    onRowSelect?.(row.original);
                  }}
                  onKeyDown={(e) => handleRowKeyDown(index, row.original, e)}
                  className={`group table-row-density hover:bg-raised focus-visible:bg-raised focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-[-2px] focus-visible:outline-accent ${
                    onRowSelect ? "cursor-pointer" : ""
                  }`}
                >
                  {row.getVisibleCells().map((cell, idx) => (
                    <td
                      key={cell.id}
                      className={`px-3 whitespace-nowrap ${
                        idx === 0
                          ? "sticky left-0 z-10 bg-panel font-medium text-text-heading group-hover:bg-raised"
                          : "tabular-nums-mono text-text-primary"
                      }`}
                    >
                      {flexRender(cell.column.columnDef.cell, cell.getContext())}
                    </td>
                  ))}
                </tr>
              ))}
              {paddingBottom > 0 && (
                <tr aria-hidden="true">
                  <td style={{ height: paddingBottom }} colSpan={columns.length} />
                </tr>
              )}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
