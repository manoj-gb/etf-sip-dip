import * as Dialog from "@radix-ui/react-dialog";
import { CornerDownLeft, Search } from "lucide-react";
import { useEffect, useMemo, useRef, useState, type KeyboardEvent } from "react";
import { useNavigate } from "react-router-dom";
import { apiFetch } from "../../api/client";
import { useTheme } from "../../design-system/ThemeProvider";
import { fuzzyMatch } from "../../lib/fuzzy";
import { NAV_ITEMS } from "./navigation";

interface CommandEntry {
  id: string;
  label: string;
  category: "Navigate" | "Preferences" | "External" | "ETF" | "Decision";
  hint?: string;
  run: () => void;
}

interface SearchHit {
  kind: "page" | "etf" | "decision";
  id: string;
  label: string;
  path: string;
}

interface CommandPaletteProps {
  open: boolean;
  onClose: () => void;
  initialQuery?: string;
}

export function CommandPalette({ open, onClose, initialQuery = "" }: CommandPaletteProps) {
  const navigate = useNavigate();
  const { setPreference, setDensity, density } = useTheme();
  const [query, setQuery] = useState(initialQuery);
  const [activeIndex, setActiveIndex] = useState(0);
  const [remote, setRemote] = useState<{ q: string; items: SearchHit[] }>({ q: "", items: [] });
  const [searchDebounceMs, setSearchDebounceMs] = useState<number | null>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    if (!open) return;
    const controller = new AbortController();
    void apiFetch<{ ui?: { palette_search_debounce_ms?: number } }>("/config", {
      signal: controller.signal,
    })
      .then((cfg) => {
        if (!controller.signal.aborted) {
          const ms = cfg.ui?.palette_search_debounce_ms;
          setSearchDebounceMs(typeof ms === "number" ? ms : 0);
        }
      })
      .catch(() => {
        if (!controller.signal.aborted) setSearchDebounceMs(0);
      });
    return () => controller.abort();
  }, [open]);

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

  const searchQuery = open ? query.trim() : "";

  useEffect(() => {
    if (!searchQuery || searchDebounceMs === null) return;
    const controller = new AbortController();
    const timer = window.setTimeout(() => {
      void apiFetch<{ items?: SearchHit[] }>(`/search?q=${encodeURIComponent(searchQuery)}`, {
        signal: controller.signal,
      })
        .then((body) => {
          if (!controller.signal.aborted) {
            setRemote({ q: searchQuery, items: body.items ?? [] });
          }
        })
        .catch(() => {
          if (!controller.signal.aborted) setRemote({ q: searchQuery, items: [] });
        });
    }, searchDebounceMs);
    return () => {
      window.clearTimeout(timer);
      controller.abort();
    };
  }, [searchQuery, searchDebounceMs]);

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    const local = !q
      ? commands
      : commands.filter(
          (cmd) =>
            fuzzyMatch(cmd.label, q) ||
            fuzzyMatch(cmd.category, q) ||
            (cmd.hint ? fuzzyMatch(cmd.hint, q) : false),
        );
    const seen = new Set(local.map((cmd) => cmd.hint ?? cmd.label));
    const remoteHits = searchQuery && remote.q === searchQuery ? remote.items : [];
    const extra = remoteHits
      .filter((hit) => hit.kind !== "page" || !seen.has(hit.path))
      .map((hit) => ({
        id: `${hit.kind}-${hit.id}`,
        label: hit.label,
        category:
          hit.kind === "etf"
            ? ("ETF" as const)
            : hit.kind === "decision"
              ? ("Decision" as const)
              : ("Navigate" as const),
        hint: hit.path,
        run: () => navigate(hit.path),
      }));
    return [...local, ...extra];
  }, [commands, navigate, query, remote, searchQuery]);

  const boundedIndex = filtered.length === 0 ? 0 : Math.min(activeIndex, filtered.length - 1);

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
    <Dialog.Root
      open={open}
      onOpenChange={(next) => {
        if (!next) {
          setQuery("");
          setActiveIndex(0);
          onClose();
        }
      }}
    >
      <Dialog.Portal>
        <Dialog.Overlay className="fixed inset-0 z-50 bg-black/60" />
        <Dialog.Content
          className="fixed left-1/2 top-16 z-50 w-[calc(100%-2rem)] max-w-lg origin-top -translate-x-1/2 overflow-hidden rounded-panel border border-border-strong bg-panel shadow-2xl focus:outline-none sm:top-24"
          onOpenAutoFocus={(event) => {
            event.preventDefault();
            inputRef.current?.focus();
          }}
        >
          <Dialog.Title className="sr-only">Command palette</Dialog.Title>
          <Dialog.Description className="sr-only">
            Search pages, commands, and theme preferences.
          </Dialog.Description>
          <div>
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
              <kbd className="rounded-control border border-border bg-raised px-1.5 py-0.5 font-mono text-label text-text-muted">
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
                        <span className="text-label uppercase tracking-wide text-text-muted">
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
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  );
}
