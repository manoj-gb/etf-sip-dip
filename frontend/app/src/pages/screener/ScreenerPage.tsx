import { useQuery } from "@tanstack/react-query";
import type { ColumnDef } from "@tanstack/react-table";
import { useMemo, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { apiFetch } from "../../api/client";
import { useAction } from "../../api/useAction";
import type { components } from "../../api/generated/screener";
import {
  Button,
  DataTable,
  EmptyState,
  FilterBar,
  Input,
  StickyActionBar,
  Toggle,
  useToast,
} from "../../design-system";
import { useMotionTokens } from "../../design-system/MotionProvider";
import { formatIstDateTime } from "../../lib/format";
import { readRecentEtfs, type RecentEtf } from "../../lib/recentEtfs";
import { metricText, PageHeader, QueryGate, triggerDownload } from "../page-kit";

type ScreenQuery = components["schemas"]["ScreenQuery"];
type ScreenResult = components["schemas"]["ScreenResult"];
type EtfRow = components["schemas"]["EtfRow"] & { liquidity_warning?: boolean };

const CATEGORIES = ["EQUITY", "DEBT", "COMMODITY", "GLOBAL INDICES"] as const;
const COLUMNS = [
  { key: "aum_inr", label: "AUM", unit: "inr" },
  { key: "expense_ratio_pct", label: "ER%", unit: "pct" },
  { key: "tracking_error", label: "TE%", unit: "pct" },
  { key: "premium_pct", label: "Prem%", unit: "pct" },
  { key: "return_1m", label: "1M", unit: "pct" },
  { key: "return_1y", label: "1Y", unit: "pct" },
  { key: "cagr_5y", label: "5Y", unit: "pct" },
  { key: "vol", label: "Vol", unit: "pct" },
] as const;

const RANGE_FILTERS = [
  { key: "aum_inr", label: "AUM (Rs)", side: "min" as const },
  { key: "expense_ratio_pct", label: "Expense ratio % max", side: "max" as const },
  { key: "tracking_error", label: "Tracking error % max", side: "max" as const },
  { key: "premium_pct", label: "Premium % max", side: "max" as const },
  { key: "avg_traded_value_3m", label: "Traded value 3M min", side: "min" as const },
  { key: "return_1y", label: "1Y return % min", side: "min" as const },
  { key: "vol", label: "Volatility % max", side: "max" as const },
  { key: "dist_sma_200", label: "Distance from SMA 200 min", side: "min" as const },
];

interface SavedScreen {
  id: number;
  name: string;
  filters?: Partial<ScreenQuery> & { filters?: ScreenQuery["filters"] };
  sort?: ScreenQuery["sort"];
  is_preset?: boolean;
}

interface CompareRow {
  symbol: string;
  category: string;
  metrics?: EtfRow["metrics"];
}

function metricOf(row: EtfRow, key: string) {
  return row.metrics?.[key];
}

export function ScreenerPage() {
  const navigate = useNavigate();
  const { push } = useToast();
  const motion = useMotionTokens();
  const [categories, setCategories] = useState<string[]>([]);
  const [search, setSearch] = useState("");
  const [includeInactive, setIncludeInactive] = useState(false);
  const [bounds, setBounds] = useState<Record<string, string>>({});
  const [sort, setSort] = useState<NonNullable<ScreenQuery["sort"]>>({
    metric: "aum_inr",
    dir: "desc",
  });
  const [page, setPage] = useState(1);
  const [selected, setSelected] = useState<string[]>([]);
  const [screenName, setScreenName] = useState("");
  const [compareRows, setCompareRows] = useState<CompareRow[] | null>(null);
  const [basketNote, setBasketNote] = useState<string | null>(null);

  const filters = useMemo(
    () =>
      RANGE_FILTERS.flatMap((item) => {
        const raw = bounds[item.key];
        if (raw === undefined || raw.trim() === "") return [];
        const number = Number(raw);
        if (!Number.isFinite(number)) return [];
        return [{ metric: item.key, [item.side]: number }];
      }),
    [bounds],
  );

  const body = useMemo<ScreenQuery>(
    () => ({
      categories,
      search,
      include_inactive: includeInactive,
      filters,
      sort,
      page,
      page_size: 50,
    }),
    [categories, search, includeInactive, filters, sort, page],
  );

  const screensQuery = useQuery({
    queryKey: ["etfs", "screens"],
    queryFn: ({ signal }) => apiFetch<{ items: SavedScreen[] }>("/screens", { signal }),
  });

  const screenQuery = useQuery({
    queryKey: ["etfs", "screen", body],
    queryFn: ({ signal }) => apiFetch<ScreenResult>("/etfs", { method: "POST", body, signal }),
  });

  const saveAction = useAction<{ name: string }, unknown>({
    actionKey: "screener-save",
    fn: (input, ctx) =>
      apiFetch("/screens", {
        method: "POST",
        body: { name: input.name, filters: body, sort },
        idempotencyKey: ctx.idempotencyKey,
      }),
    invalidateKeys: [["etfs", "screens"]],
    onSuccess: () => push({ tone: "success", title: "Screen saved" }),
    onError: (err) =>
      push({ tone: "error", title: "Could not save screen", description: err.message }),
  });

  const basketAction = useAction<string[], { items?: unknown[] }>({
    actionKey: "screener-basket",
    fn: async (symbols, ctx) => {
      let last: { items?: unknown[] } = {};
      for (const symbol of symbols) {
        last = await apiFetch(`/etfs/${encodeURIComponent(symbol)}/basket`, {
          method: "POST",
          idempotencyKey: `${ctx.idempotencyKey}:${symbol}`,
        });
      }
      return last;
    },
    onSuccess: () => setBasketNote("Added to the SIP basket draft with weight 0."),
    onError: (err) => setBasketNote(err.message),
  });

  const compareAction = useAction<string[], { items: CompareRow[] }>({
    actionKey: "screener-compare",
    fn: (symbols) => apiFetch(`/etfs/compare?symbols=${encodeURIComponent(symbols.join(","))}`),
    onSuccess: (result) => setCompareRows(result.items),
    onError: (err) => push({ tone: "error", title: "Compare failed", description: err.message }),
  });

  const csvAction = useAction<void, string>({
    actionKey: "screener-csv",
    fn: () => apiFetch<string>("/etfs/export.csv", { method: "POST", body }),
    onSuccess: (csv) => triggerDownload("etfs.csv", csv, "text/csv"),
    onError: (err) => push({ tone: "error", title: "CSV export failed", description: err.message }),
  });

  const items = screenQuery.data?.items ?? [];
  const recent: RecentEtf[] = readRecentEtfs().slice(0, motion.recentEtfLimit);

  const toggleSelect = (symbol: string, checked: boolean) => {
    setSelected((prev) => {
      if (checked) {
        if (prev.includes(symbol) || prev.length >= 4) return prev;
        return [...prev, symbol];
      }
      return prev.filter((item) => item !== symbol);
    });
  };

  const columns = useMemo<ColumnDef<EtfRow, unknown>[]>(
    () => [
      {
        id: "select",
        header: "",
        cell: ({ row }) => {
          const symbol = row.original.symbol ?? "";
          return (
            <input
              type="checkbox"
              checked={selected.includes(symbol)}
              aria-label={`Select ${symbol}`}
              onClick={(event) => event.stopPropagation()}
              onChange={(event) => toggleSelect(symbol, event.target.checked)}
            />
          );
        },
      },
      {
        accessorKey: "name",
        header: "Name",
        cell: ({ row }) => {
          const symbol = row.original.symbol ?? "";
          return (
            <div>
              <Link
                to={`/screener/${encodeURIComponent(symbol)}`}
                className="font-medium text-accent-text hover:underline"
              >
                {row.original.name || symbol}
              </Link>
              <p
                className={`text-label ${row.original.liquidity_warning ? "text-warn" : "text-text-muted"}`}
              >
                {symbol}
                {row.original.liquidity_warning ? " · thin" : ""}
              </p>
            </div>
          );
        },
      },
      { accessorKey: "category", header: "Cat" },
      ...COLUMNS.map((column) => ({
        id: column.key,
        header: column.label,
        accessorFn: (row: EtfRow) => metricOf(row, column.key)?.value ?? null,
        cell: ({ row }: { row: { original: EtfRow } }) =>
          metricText(metricOf(row.original, column.key), column.unit),
      })),
    ],
    [selected],
  );

  const applyPreset = (screen: SavedScreen) => {
    const next = screen.filters || {};
    setCategories(next.categories ?? []);
    setSearch(next.search ?? "");
    const nextBounds: Record<string, string> = {};
    for (const item of next.filters || []) {
      const value = item.max ?? item.min;
      if (value !== undefined) nextBounds[item.metric] = String(value);
    }
    setBounds(nextBounds);
    if (screen.sort) setSort(screen.sort);
    setPage(1);
  };

  const presets = (screensQuery.data?.items ?? []).filter((item) => item.is_preset);
  const selectedCount = selected.length;

  return (
    <div className="space-y-5 pb-20 sm:pb-0">
      <PageHeader
        title="ETF Screener"
        description="Filter NSE ETFs by cost, tracking error, liquidity, and returns. Select up to four rows to compare or add to the SIP basket."
      />

      {screenQuery.data?.stale && (
        <p
          role="status"
          className="rounded-panel border border-warn/50 bg-panel px-3 py-2 text-table text-warn"
        >
          Metrics are stale. Last refresh{" "}
          {screenQuery.data.last_refresh
            ? formatIstDateTime(screenQuery.data.last_refresh)
            : "never"}
          .
        </p>
      )}

      {recent.length > 0 && (
        <div className="flex flex-wrap gap-2" aria-label="Recently viewed ETFs">
          <span className="text-label text-text-muted">Recently viewed</span>
          {recent.map((item) => (
            <Link
              key={item.symbol}
              to={`/screener/${encodeURIComponent(item.symbol)}`}
              className="rounded-control border border-border bg-raised px-2 py-1 text-table text-accent-text hover:underline"
            >
              {item.symbol}
            </Link>
          ))}
        </div>
      )}

      {presets.length > 0 && (
        <div className="flex flex-wrap gap-2" aria-label="Preset screens">
          {presets.map((screen) => (
            <Button key={screen.id} size="sm" onClick={() => applyPreset(screen)}>
              {screen.name}
            </Button>
          ))}
        </div>
      )}

      <FilterBar
        search={search}
        onSearchChange={(value) => {
          setSearch(value);
          setPage(1);
        }}
        searchPlaceholder="Symbol or index name"
        chips={CATEGORIES.map((name) => ({
          id: name,
          label: name,
          active: categories.includes(name),
        }))}
        onToggleChip={(id) => {
          setCategories((prev) =>
            prev.includes(id) ? prev.filter((item) => item !== id) : [...prev, id],
          );
          setPage(1);
        }}
        onReset={() => {
          setSearch("");
          setCategories([]);
          setBounds({});
          setIncludeInactive(false);
          setPage(1);
        }}
      />

      <div className="flex flex-wrap items-center gap-4">
        <Toggle
          label="Include inactive"
          checked={includeInactive}
          onCheckedChange={(checked) => {
            setIncludeInactive(checked);
            setPage(1);
          }}
        />
        <Input
          label="Screen name"
          value={screenName}
          onChange={(event) => setScreenName(event.target.value)}
        />
        <Button
          size="sm"
          disabled={!screenName.trim() || saveAction.isPending}
          loading={saveAction.isPending}
          onClick={() => saveAction.execute({ name: screenName.trim() })}
        >
          Save
        </Button>
        <Button size="sm" loading={csvAction.isPending} onClick={() => csvAction.execute()}>
          CSV
        </Button>
      </div>

      <div className="grid grid-cols-1 gap-4 xl:grid-cols-[240px_minmax(0,1fr)]">
        <aside className="space-y-3 rounded-panel border border-border bg-panel p-3">
          <h2 className="text-section font-semibold text-text-heading">Filters</h2>
          {RANGE_FILTERS.map((item) => (
            <Input
              key={item.key}
              label={item.label}
              inputMode="decimal"
              value={bounds[item.key] ?? ""}
              onChange={(event) => {
                const value = event.target.value;
                setBounds((prev) => ({ ...prev, [item.key]: value }));
                setPage(1);
              }}
            />
          ))}
        </aside>

        <section className="space-y-3">
          <div className="flex flex-wrap items-center gap-2">
            <Button
              variant="primary"
              size="sm"
              disabled={selectedCount < 2 || selectedCount > 4 || compareAction.isPending}
              loading={compareAction.isPending}
              onClick={() => compareAction.execute(selected)}
            >
              Compare (up to 4)
            </Button>
            <Button
              size="sm"
              disabled={selectedCount === 0 || basketAction.isPending}
              loading={basketAction.isPending}
              onClick={() => basketAction.execute(selected)}
            >
              Add to SIP basket
            </Button>
            <span className="text-table text-text-muted">{screenQuery.data?.total ?? 0} ETFs</span>
          </div>
          {basketNote && <p className="text-table text-text-primary">{basketNote}</p>}
          {compareRows && (
            <div className="overflow-x-auto rounded-panel border border-border">
              <table className="w-full text-table">
                <caption className="sr-only">ETF comparison</caption>
                <thead>
                  <tr className="text-left text-text-muted">
                    <th className="p-2">Symbol</th>
                    <th className="p-2">Category</th>
                    <th className="p-2">ER%</th>
                    <th className="p-2">TE%</th>
                  </tr>
                </thead>
                <tbody>
                  {compareRows.map((row) => (
                    <tr key={row.symbol} className="border-t border-border">
                      <td className="p-2">{row.symbol}</td>
                      <td className="p-2">{row.category}</td>
                      <td className="p-2">{metricText(row.metrics?.expense_ratio_pct, "pct")}</td>
                      <td className="p-2">{metricText(row.metrics?.tracking_error, "pct")}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          <QueryGate
            isPending={screenQuery.isPending}
            error={screenQuery.error}
            onRetry={() => void screenQuery.refetch()}
            pendingLabel="Loading ETF screen"
          >
            {items.length === 0 ? (
              <EmptyState
                title="No ETFs match"
                description="Relax filters or clear the search to see more of the NSE universe."
                actionLabel="Reset filters"
                onAction={() => {
                  setSearch("");
                  setCategories([]);
                  setBounds({});
                  setPage(1);
                }}
              />
            ) : (
              <DataTable
                data={items}
                columns={columns}
                caption="NSE ETF screener"
                emptyTitle="No ETFs match"
                emptyDescription="Relax filters."
                exportFilename="etfs-page.csv"
                onRowSelect={(row) => {
                  if (row.symbol) navigate(`/screener/${encodeURIComponent(row.symbol)}`);
                }}
              />
            )}
          </QueryGate>

          <div className="flex items-center gap-3">
            <Button
              size="sm"
              disabled={page <= 1}
              onClick={() => setPage((prev) => Math.max(1, prev - 1))}
            >
              Previous
            </Button>
            <span className="text-table text-text-muted">Page {page}</span>
            <Button
              size="sm"
              disabled={items.length < 50}
              onClick={() => setPage((prev) => prev + 1)}
            >
              Next
            </Button>
            <span className="text-label text-text-muted">
              Sort {sort.metric} {sort.dir}
            </span>
            <Button
              size="sm"
              variant="ghost"
              onClick={() =>
                setSort((prev) => ({
                  metric: prev.metric,
                  dir: prev.dir === "asc" ? "desc" : "asc",
                }))
              }
            >
              Flip sort
            </Button>
          </div>
        </section>
      </div>

      <StickyActionBar>
        <Button
          variant="primary"
          size="sm"
          disabled={selectedCount < 2 || selectedCount > 4 || compareAction.isPending}
          loading={compareAction.isPending}
          onClick={() => compareAction.execute(selected)}
        >
          Compare (up to 4)
        </Button>
        <Button
          size="sm"
          disabled={selectedCount === 0 || basketAction.isPending}
          loading={basketAction.isPending}
          onClick={() => basketAction.execute(selected)}
        >
          Add to SIP basket
        </Button>
      </StickyActionBar>
    </div>
  );
}
