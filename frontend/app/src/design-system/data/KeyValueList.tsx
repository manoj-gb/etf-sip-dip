export interface KeyValueItem {
  label: string;
  value: string;
  tone?: "default" | "up" | "down" | "warn";
}

export function KeyValueList({ items }: { items: readonly KeyValueItem[] }) {
  return (
    <dl className="divide-y divide-border rounded-panel border border-border bg-panel">
      {items.map((item) => {
        const toneClass =
          item.tone === "up"
            ? "text-up"
            : item.tone === "down"
              ? "text-down"
              : item.tone === "warn"
                ? "text-warn"
                : "text-text-heading";
        return (
          <div
            key={item.label}
            className="flex items-center justify-between gap-4 px-3 py-2 text-table"
          >
            <dt className="truncate text-text-muted">{item.label}</dt>
            <dd className={`tabular-nums-mono shrink-0 font-medium ${toneClass}`}>{item.value}</dd>
          </div>
        );
      })}
    </dl>
  );
}
