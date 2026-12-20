import { CircleHelp, Menu, OctagonAlert, Search, ShieldCheck } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import type { ShellStatus } from "../../api/useShellStatus";
import type { UseActionReturn } from "../../api/useAction";
import { ConfirmDialog } from "../../design-system/primitives/ConfirmDialog";
import { useTheme } from "../../design-system/ThemeProvider";
import type { ThemePreference } from "../../design-system/tokens";
import { formatIstTime, type MarketStatus } from "../../lib/format";

interface TopBarProps {
  status: ShellStatus;
  killSwitchAction: UseActionReturn<{ enabled: boolean }, { enabled: boolean }>;
  onOpenPalette: (query?: string) => void;
  onOpenMobileMenu: () => void;
}

const MARKET_CHIP: Record<MarketStatus, { label: string; toneClass: string }> = {
  open: { label: "Open", toneClass: "text-up border-up/40" },
  decision_window: { label: "Pre-close window", toneClass: "text-warn border-warn/50" },
  post_cutoff: { label: "Post-cutoff", toneClass: "text-info border-info/40" },
  closed: { label: "Closed", toneClass: "text-text-muted border-border" },
};

const THEME_OPTIONS: readonly { value: ThemePreference; label: string }[] = [
  { value: "dark", label: "Dark" },
  { value: "light", label: "Light" },
  { value: "system", label: "System" },
];

export function TopBar({ status, killSwitchAction, onOpenPalette, onOpenMobileMenu }: TopBarProps) {
  const { preference, setPreference } = useTheme();
  const [clock, setClock] = useState(() => formatIstTime(new Date()));
  const [confirmRelease, setConfirmRelease] = useState(false);
  const [searchOpen, setSearchOpen] = useState(false);
  const [searchValue, setSearchValue] = useState("");
  const searchRef = useRef<HTMLInputElement>(null);
  const themeRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const id = setInterval(() => setClock(formatIstTime(new Date())), 15_000);
    return () => clearInterval(id);
  }, []);

  const statusKnown = status.killSwitchKnown;
  const isLive = statusKnown && status.mode === "live";
  const marketChip = MARKET_CHIP[status.marketStatus];
  const killSwitchOn = statusKnown && status.killSwitch;
  const modeLabel = !statusKnown ? "UNKNOWN" : isLive ? "LIVE" : "PAPER";
  const modeToneClass = !statusKnown
    ? "border-border bg-raised text-text-muted"
    : isLive
      ? "border-warn bg-raised text-warn"
      : "border-info/50 bg-raised text-info";

  const handleKillSwitchClick = () => {
    if (killSwitchAction.isPending) return;
    if (killSwitchOn) {
      killSwitchAction.reset();
      setConfirmRelease(true);
    } else if (status.killSwitchKnown) {
      void killSwitchAction.execute({ enabled: true });
    }
  };

  const handleConfirmRelease = () => {
    void killSwitchAction.execute({ enabled: false }).then((res) => {
      if (res !== undefined) {
        setConfirmRelease(false);
      }
    });
  };

  return (
    <header
      className={`sticky top-0 z-20 flex min-h-topbar flex-wrap items-center justify-between gap-2 bg-panel px-3 py-1.5 sm:px-4 ${
        isLive ? "border-b-2 border-warn" : "border-b border-border"
      }`}
    >
      <div className="flex items-center gap-2">
        <button
          type="button"
          onClick={onOpenMobileMenu}
          aria-label="Open navigation menu"
          className="rounded-control border border-border p-1.5 text-text-primary hover:bg-raised sm:hidden"
        >
          <Menu className="h-4 w-4" aria-hidden="true" />
        </button>

        {searchOpen ? (
          <input
            ref={searchRef}
            type="search"
            value={searchValue}
            aria-label="Search pages, ETFs, commands"
            placeholder="Search pages, ETFs, commands..."
            className="min-h-[40px] w-56 rounded-control border border-border bg-raised px-2.5 text-table text-text-heading placeholder:text-text-muted focus:border-accent focus:outline-none"
            onChange={(event) => setSearchValue(event.target.value)}
            onKeyDown={(event) => {
              if (event.key === "Escape") {
                event.preventDefault();
                setSearchOpen(false);
                setSearchValue("");
              }
              if (event.key === "Enter") {
                event.preventDefault();
                onOpenPalette(searchValue);
                setSearchOpen(false);
              }
            }}
          />
        ) : (
          <button
            type="button"
            onClick={() => {
              setSearchOpen(true);
              window.setTimeout(() => searchRef.current?.focus(), 0);
            }}
            title="Open command palette (Ctrl+K)"
            className="inline-flex min-h-[40px] items-center gap-2 rounded-control border border-border bg-raised px-2.5 py-1 text-table text-text-muted hover:border-border-strong hover:text-text-primary"
          >
            <Search className="h-3.5 w-3.5" aria-hidden="true" />
            <span className="hidden md:inline">Search pages, ETFs, commands...</span>
            <span className="md:hidden">Search</span>
            <kbd className="hidden rounded-control border border-border bg-panel px-1.5 py-0.5 font-mono text-label text-text-muted sm:inline">
              Ctrl+K
            </kbd>
          </button>
        )}
      </div>

      <div className="flex flex-wrap items-center gap-2">
        <span
          className={`inline-flex items-center rounded-control border bg-raised px-2 py-0.5 text-label font-medium ${marketChip.toneClass}`}
        >
          {marketChip.label}
        </span>

        <span
          className="tabular-nums-mono hidden text-label text-text-muted sm:inline"
          title="Current India Standard Time"
        >
          {clock}
        </span>

        <span
          data-testid="mode-badge"
          className={`inline-flex items-center rounded-control border px-2 py-0.5 text-label font-semibold uppercase tracking-wide ${modeToneClass}`}
        >
          {modeLabel}
        </span>

        {killSwitchOn ? (
          <button
            type="button"
            onClick={handleKillSwitchClick}
            aria-busy={killSwitchAction.isPending || undefined}
            className="inline-flex items-center gap-1.5 rounded-control border border-danger-surface bg-danger-surface px-2.5 py-0.5 text-label font-semibold text-accent-fg hover:opacity-90"
          >
            <OctagonAlert className="h-3.5 w-3.5" aria-hidden="true" />
            <span>{killSwitchAction.isPending ? "Updating..." : "KILL SWITCH ON"}</span>
          </button>
        ) : !status.killSwitchKnown ? (
          <button
            type="button"
            disabled
            aria-label="Kill switch status unknown"
            title="Kill switch status could not be loaded"
            className="inline-flex cursor-not-allowed items-center gap-1.5 rounded-control border border-border bg-raised px-2 py-0.5 text-label font-medium text-text-muted opacity-80"
          >
            <CircleHelp className="h-3.5 w-3.5" aria-hidden />
            <span className="hidden lg:inline">Kill switch: Unknown</span>
          </button>
        ) : (
          <div className="flex flex-col items-end gap-1">
            <button
              type="button"
              onClick={handleKillSwitchClick}
              aria-label={killSwitchAction.isPending ? "Halting..." : "Kill switch: Off"}
              aria-busy={killSwitchAction.isPending || undefined}
              aria-disabled={killSwitchAction.isPending || undefined}
              title="Immediately halt new engine decisions and order actions"
              className="inline-flex items-center gap-1.5 rounded-control border border-border bg-raised px-2 py-0.5 text-label font-medium text-text-primary hover:border-down hover:text-down"
            >
              <ShieldCheck className="h-3.5 w-3.5 text-up" aria-hidden />
              <span className="hidden lg:inline">
                {killSwitchAction.isPending ? "Halting..." : "Kill switch: Off"}
              </span>
            </button>
            {!killSwitchAction.isPending && killSwitchAction.error && (
              <div
                role="alert"
                className="max-w-xs rounded-control border border-down bg-raised px-2 py-1 text-label text-down"
              >
                <span className="font-medium">{killSwitchAction.error.message}</span>
                {killSwitchAction.error.correlationId && (
                  <span className="tabular-nums-mono ml-1 text-text-muted">
                    Ref: {killSwitchAction.error.correlationId}
                  </span>
                )}
                <button
                  type="button"
                  onClick={() => void killSwitchAction.retry()}
                  className="ml-2 font-medium text-text-heading underline hover:no-underline"
                >
                  Retry
                </button>
              </div>
            )}
          </div>
        )}

        <div
          ref={themeRef}
          role="group"
          aria-label="Theme"
          className="inline-flex rounded-control border border-border bg-raised p-0.5"
        >
          {THEME_OPTIONS.map((opt) => {
            const active = preference === opt.value;
            return (
              <button
                key={opt.value}
                type="button"
                aria-pressed={active}
                onClick={() => {
                  const rect = themeRef.current?.getBoundingClientRect();
                  if (rect) {
                    document.documentElement.style.setProperty(
                      "--wipe-x",
                      `${rect.left + rect.width / 2}px`,
                    );
                    document.documentElement.style.setProperty(
                      "--wipe-y",
                      `${rect.top + rect.height / 2}px`,
                    );
                    document.documentElement.classList.add("theme-wipe");
                    window.setTimeout(
                      () => document.documentElement.classList.remove("theme-wipe"),
                      360,
                    );
                  }
                  setPreference(opt.value);
                }}
                className={`min-h-[40px] rounded-control px-2 py-0.5 text-label font-medium transition-colors ${
                  active ? "bg-accent text-accent-fg" : "text-text-primary hover:bg-panel"
                }`}
              >
                {opt.label}
              </button>
            );
          })}
        </div>
      </div>

      <ConfirmDialog
        open={confirmRelease}
        onOpenChange={setConfirmRelease}
        title="Release kill switch?"
        description="Releasing the kill switch allows scheduled decisions and order submission to resume."
        confirmLabel="Confirm"
        pendingLabel="Releasing..."
        cancelLabel="Cancel"
        tone="danger"
        isPending={killSwitchAction.isPending}
        isSlow={killSwitchAction.isSlow}
        error={killSwitchAction.error}
        onConfirm={handleConfirmRelease}
        onRetry={() =>
          void killSwitchAction.execute({ enabled: false }).then((res) => {
            if (res !== undefined) {
              setConfirmRelease(false);
            }
          })
        }
      >
        <p>
          Current execution mode is <strong className="text-text-heading">{modeLabel}</strong>.
          Confirm only after verifying market feed health and open positions.
        </p>
      </ConfirmDialog>
    </header>
  );
}
