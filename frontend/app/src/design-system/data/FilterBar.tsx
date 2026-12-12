import { RotateCcw, Search } from "lucide-react";
import { useRef, type KeyboardEvent } from "react";

export interface FilterChip {
  id: string;
  label: string;
  active: boolean;
}

export interface FilterBarProps {
  search: string;
  onSearchChange: (value: string) => void;
  searchPlaceholder?: string;
  chips: readonly FilterChip[];
  onToggleChip: (id: string) => void;
  onReset?: () => void;
}

/**
 * Keyboard-accessible filter bar (US3 / T011):
 * - Escape inside search clears the current query.
 * - ArrowLeft / ArrowRight / Home / End move focus across filter chips.
 */
export function FilterBar({
  search,
  onSearchChange,
  searchPlaceholder = "Filter symbols or names...",
  chips,
  onToggleChip,
  onReset,
}: FilterBarProps) {
  const activeCount = chips.filter((c) => c.active).length + (search.trim() ? 1 : 0);
  const chipRefs = useRef<Array<HTMLButtonElement | null>>([]);

  const handleChipKeyDown = (index: number, event: KeyboardEvent<HTMLButtonElement>) => {
    if (chips.length === 0) return;
    let nextIndex: number | null = null;
    if (event.key === "ArrowRight") {
      nextIndex = (index + 1) % chips.length;
    } else if (event.key === "ArrowLeft") {
      nextIndex = (index - 1 + chips.length) % chips.length;
    } else if (event.key === "Home") {
      nextIndex = 0;
    } else if (event.key === "End") {
      nextIndex = chips.length - 1;
    }
    if (nextIndex !== null) {
      event.preventDefault();
      chipRefs.current[nextIndex]?.focus();
    }
  };

  return (
    <div
      role="region"
      aria-label="Filters"
      className="flex flex-wrap items-center gap-2 rounded-panel border border-border bg-panel p-3"
    >
      <div className="relative min-w-[200px] flex-1">
        <Search
          className="pointer-events-none absolute left-2.5 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-text-muted"
          aria-hidden="true"
        />
        <input
          type="search"
          value={search}
          onChange={(e) => onSearchChange(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Escape" && search) {
              e.preventDefault();
              onSearchChange("");
            }
          }}
          placeholder={searchPlaceholder}
          aria-label={searchPlaceholder}
          className="h-8 w-full rounded-control border border-border bg-raised pl-8 pr-2.5 text-table text-text-heading placeholder:text-text-muted focus:border-accent focus:outline-none"
        />
      </div>

      <div role="group" aria-label="Filter chips" className="flex flex-wrap items-center gap-1.5">
        {chips.map((chip, idx) => (
          <button
            key={chip.id}
            ref={(el) => {
              chipRefs.current[idx] = el;
            }}
            type="button"
            aria-pressed={chip.active}
            onClick={() => onToggleChip(chip.id)}
            onKeyDown={(e) => handleChipKeyDown(idx, e)}
            className={`rounded-control border px-2.5 py-1 text-label font-medium transition-colors ${
              chip.active
                ? "border-accent bg-accent text-accent-fg"
                : "border-border bg-raised text-text-primary hover:border-border-strong hover:text-text-heading"
            }`}
          >
            {chip.label}
          </button>
        ))}
      </div>

      {onReset && activeCount > 0 && (
        <button
          type="button"
          onClick={onReset}
          className="inline-flex items-center gap-1 rounded-control border border-border bg-raised px-2.5 py-1 text-label font-medium text-text-muted hover:text-text-heading"
        >
          <RotateCcw className="h-3 w-3" aria-hidden="true" />
          Reset ({activeCount})
        </button>
      )}
    </div>
  );
}
