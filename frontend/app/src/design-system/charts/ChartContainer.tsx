import { Table2, TrendingUp } from "lucide-react";
import { useState, type ReactNode } from "react";
import { EmptyState, ErrorState, Skeleton } from "../primitives/States";

export interface ChartContainerProps {
  title: string;
  subtitle?: string;
  actions?: ReactNode;
  isLoading?: boolean;
  error?: string | null;
  correlationId?: string | null;
  onRetry?: () => void;
  isEmpty?: boolean;
  emptyMessage?: string;
  tableHeaders: readonly string[];
  tableRows: readonly (readonly string[])[];
  children: ReactNode;
}

/**
 * Shared accessible frame for every chart: provides loading/empty/error states
 * and a "View as table" fallback meeting WCAG 2.1 AA (FR-004 / US3).
 */
export function ChartContainer({
  title,
  subtitle,
  actions,
  isLoading = false,
  error = null,
  correlationId,
  onRetry,
  isEmpty = false,
  emptyMessage = "No data points available for the selected range.",
  tableHeaders,
  tableRows,
  children,
}: ChartContainerProps) {
  const [asTable, setAsTable] = useState(false);

  return (
    <section
      aria-label={title}
      className="flex flex-col overflow-hidden rounded-panel border border-border bg-panel"
    >
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-border px-4 py-3">
        <div>
          <h3 className="text-section font-semibold text-text-heading">{title}</h3>
          {subtitle && <p className="text-label text-text-muted">{subtitle}</p>}
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {actions}
          <button
            type="button"
            aria-pressed={asTable}
            onClick={() => setAsTable((prev) => !prev)}
            className="inline-flex items-center gap-1.5 rounded-control border border-border bg-raised px-2.5 py-1 text-label font-medium text-text-primary hover:border-border-strong hover:text-text-heading"
          >
            {asTable ? (
              <>
                <TrendingUp className="h-3.5 w-3.5" aria-hidden="true" />
                View as chart
              </>
            ) : (
              <>
                <Table2 className="h-3.5 w-3.5" aria-hidden="true" />
                View as table
              </>
            )}
          </button>
        </div>
      </div>

      <div className="p-4">
        {isLoading ? (
          <Skeleton lines={5} label={`Loading ${title}`} />
        ) : error ? (
          <ErrorState message={error} correlationId={correlationId} onRetry={onRetry} />
        ) : isEmpty ? (
          <EmptyState title="No chart data" description={emptyMessage} />
        ) : asTable ? (
          <div tabIndex={0} className="max-h-72 overflow-auto rounded-control border border-border">
            <table className="w-full border-collapse text-left text-table">
              <caption className="sr-only">{title} data table</caption>
              <thead>
                <tr className="border-b border-border bg-raised text-label uppercase tracking-wide text-text-muted">
                  {tableHeaders.map((header) => (
                    <th key={header} className="px-3 py-2 font-medium whitespace-nowrap">
                      {header}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {tableRows.map((row, rowIdx) => (
                  <tr key={rowIdx} className="table-row-density hover:bg-raised">
                    {row.map((cell, cellIdx) => (
                      <td
                        key={cellIdx}
                        className={`px-3 whitespace-nowrap ${
                          cellIdx > 0 ? "tabular-nums-mono" : "font-medium text-text-heading"
                        }`}
                      >
                        {cell}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          children
        )}
      </div>
    </section>
  );
}
