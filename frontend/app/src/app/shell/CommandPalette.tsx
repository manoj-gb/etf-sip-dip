import { CornerDownLeft, Search } from "lucide-react";
import { useEffect, useMemo, useRef, useState, type KeyboardEvent } from "react";
import { useNavigate } from "react-router-dom";
import { useTheme } from "../../design-system/ThemeProvider";
import { NAV_ITEMS } from "./navigation";

interface CommandEntry {
  id: string;
  label: string;
  category: "Navigate" | "Preferences" | "External";
  hint?: string;
  run: () => void;
}

interface CommandPaletteProps {
  open: boolean;
  onClose: () => void;
}

export function CommandPalette({ open, onClose }: CommandPaletteProps) {
  const navigate = useNavigate();
  const { setPreference, setDensity, density } = useTheme();
  const [query, setQuery] = useState("");
  const [activeIndex, setActiveIndex] = useState(0);
  const inputRef = useRef<HTMLInputElement>(null);

  const commands = useMemo<CommandEntry[]>(
    () => [
      ...NAV_ITEMS.map((item) => ({
        id: `nav-${item.id}`,
        label: item.label,
        category: "Navigate" as const,
        hint: item.locked ? "Locked" : item.path,
        run: () => navigate(item.path),
      })),
      {
        id: "pref-dark",
        label: "Switch to Dark theme",
        category: "Preferences",
        run: () => setPreference("dark"),
      },
      {
        id: "pref-light",
        label: "Switch to Light theme",
        category: "Preferences",
        run: () => setPreference("light"),
      },
      {
        id: "pref-density",
        label:
          density === "compact"
            ? "Switch table density to Comfortable (40px)"
            : "Switch table density to Compact (32px)",
        category: "Preferences",
        run: () => setDensity(density === "compact" ? "comfortable" : "compact"),
      },
      {
        id: "ext-legacy",
        label: "Open current vanilla console",
        category: "External",
        hint: "/",
        run: () => {
          window.location.assign("/");
        },
      },
    ],
    [density, navigate, setDensity, setPreference],
  );

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return commands;
    return commands.filter(
      (cmd) =>
        cmd.label.toLowerCase().includes(q) ||
        cmd.category.toLowerCase().includes(q) ||
        (cmd.hint && cmd.hint.toLowerCase().includes(q)),
    );
  }, [commands, query]);

  const boundedIndex = filtered.length === 0 ? 0 : Math.min(activeIndex, filtered.length - 1);

  useEffect(() => {
    if (!open) return;
    inputRef.current?.focus();
  }, [open]);

  if (!open) return null;

  const executeAndClose = (entry: CommandEntry) => {
    entry.run();
    setQuery("");
    setActiveIndex(0);
    onClose();
  };

  const handleKeyDown = (event: KeyboardEvent<HTMLInputElement>) => {
    if (event.key === "Escape") {
      event.preventDefault();
      onClose();
      return;
    }
    if (event.key === "ArrowDown") {
      event.preventDefault();
      setActiveIndex((prev) => (filtered.length === 0 ? 0 : (prev + 1) % filtered.length));
      return;
    }
    if (event.key === "ArrowUp") {
      event.preventDefault();
      setActiveIndex((prev) =>
        filtered.length === 0 ? 0 : (prev - 1 + filtered.length) % filtered.length,
      );
      return;
    }
    if (event.key === "Enter" && filtered[boundedIndex]) {
      event.preventDefault();
      executeAndClose(filtered[boundedIndex]);
    }
  };

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-label="Command palette"
      className="fixed inset-0 z-50 flex items-start justify-center px-4 pt-16 sm:pt-24"
    >
      <div className="fixed inset-0 bg-black/60" aria-hidden="true" onClick={onClose} />
      <div className="relative z-10 w-full max-w-lg overflow-hidden rounded-panel border border-border-strong bg-panel shadow-2xl">
        <div className="flex items-center gap-2 border-b border-border px-3 py-2.5">
          <Search className="h-4 w-4 text-text-muted" aria-hidden="true" />
          <input
            ref={inputRef}
            type="text"
            value={query}
            onChange={(e) => {
              setQuery(e.target.value);
              setActiveIndex(0);
            }}
            onKeyDown={handleKeyDown}
            placeholder="Search pages, commands, theme..."
            aria-label="Search pages and commands"
            aria-controls="command-palette-list"
            className="w-full bg-transparent text-control text-text-heading placeholder:text-text-muted focus:outline-none"
          />
          <kbd className="rounded-control border border-border bg-raised px-1.5 py-0.5 font-mono text-[10px] text-text-muted">
            Esc
          </kbd>
        </div>

        <ul
          id="command-palette-list"
          role="listbox"
          aria-label="Matching commands"
          className="max-h-72 overflow-y-auto p-1.5"
        >
          {filtered.length === 0 ? (
            <li className="px-3 py-6 text-center text-table text-text-muted">
              No matching commands for &ldquo;{query}&rdquo;.
            </li>
          ) : (
            filtered.map((entry, idx) => {
              const selected = idx === boundedIndex;
              return (
                <li
                  key={entry.id}
                  role="option"
                  aria-selected={selected}
                  onMouseEnter={() => setActiveIndex(idx)}
                  onClick={() => executeAndClose(entry)}
                  className={`flex cursor-pointer items-center justify-between rounded-control px-3 py-2 text-body ${
                    selected
                      ? "bg-raised text-text-heading ring-1 ring-inset ring-accent"
                      : "text-text-primary hover:bg-raised"
                  }`}
                >
                  <span className="flex items-center gap-2">
                    <span className="text-[10px] uppercase tracking-wide text-text-muted">
                      {entry.category}
                    </span>
                    <span className="font-medium">{entry.label}</span>
                  </span>
                  <span className="flex items-center gap-1.5 text-label text-text-muted">
                    {entry.hint && <span className="font-mono">{entry.hint}</span>}
                    {selected && <CornerDownLeft className="h-3.5 w-3.5" aria-hidden="true" />}
                  </span>
                </li>
              );
            })
          )}
        </ul>
      </div>
    </div>
  );
}
