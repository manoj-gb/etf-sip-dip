import { createContext, useContext, useEffect, useState, type ReactNode } from "react";
import { useShellStatus, type ShellStatus } from "../../api/useShellStatus";
import { StaleBanner } from "../../design-system/primitives/StaleBanner";
import { TooltipProvider } from "../../design-system/primitives/Tooltip";
import { UI_PREFS_STORAGE_KEY } from "../../design-system/ThemeProvider";
import { CommandPalette } from "./CommandPalette";
import { NavRail } from "./NavRail";
import { SignInDialog } from "./SignInDialog";
import { TopBar } from "./TopBar";

interface ShellContextValue {
  status: ShellStatus;
  isStale: boolean;
  lastUpdatedAt: Date | null;
}

const ShellContext = createContext<ShellContextValue | null>(null);

export function useShell(): ShellContextValue {
  const ctx = useContext(ShellContext);
  if (!ctx) {
    throw new Error("useShell must be used inside AppShell");
  }
  return ctx;
}

function readRailExpanded(): boolean {
  try {
    const raw = window.localStorage.getItem(UI_PREFS_STORAGE_KEY);
    if (!raw) return true;
    const parsed = JSON.parse(raw) as { railExpanded?: unknown };
    return typeof parsed.railExpanded === "boolean" ? parsed.railExpanded : true;
  } catch {
    return true;
  }
}

function writeRailExpanded(expanded: boolean): void {
  try {
    const raw = window.localStorage.getItem(UI_PREFS_STORAGE_KEY);
    const parsed = raw ? (JSON.parse(raw) as Record<string, unknown>) : {};
    window.localStorage.setItem(
      UI_PREFS_STORAGE_KEY,
      JSON.stringify({ ...parsed, railExpanded: expanded }),
    );
  } catch {
    // Ignore storage failures
  }
}

export function AppShell({ children }: { children: ReactNode }) {
  const shell = useShellStatus();
  const [railExpanded, setRailExpanded] = useState<boolean>(readRailExpanded);
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [paletteOpen, setPaletteOpen] = useState(false);
  const [paletteQuery, setPaletteQuery] = useState("");

  const toggleRail = () => {
    setRailExpanded((prev) => {
      const next = !prev;
      writeRailExpanded(next);
      return next;
    });
  };

  useEffect(() => {
    const onKeyDown = (event: KeyboardEvent) => {
      if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "k") {
        event.preventDefault();
        setPaletteOpen((prev) => !prev);
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, []);

  return (
    <ShellContext.Provider
      value={{
        status: shell.status,
        isStale: shell.isStale,
        lastUpdatedAt: shell.lastUpdatedAt,
      }}
    >
      <TooltipProvider>
        <div className="flex min-h-svh overflow-x-hidden bg-app text-text-primary">
          <NavRail
            expanded={railExpanded}
            onToggleExpand={toggleRail}
            mobileOpen={mobileMenuOpen}
            onCloseMobile={() => setMobileMenuOpen(false)}
          />

          <div className="flex min-w-0 flex-1 flex-col">
            <TopBar
              status={shell.status}
              killSwitchAction={shell.toggleKillSwitch}
              onOpenPalette={(query) => {
                setPaletteQuery(query ?? "");
                setPaletteOpen(true);
              }}
              onOpenMobileMenu={() => setMobileMenuOpen(true)}
            />

            {shell.isStale && (
              <StaleBanner
                lastUpdatedAt={shell.lastUpdatedAt}
                message={shell.isError ? undefined : "Quotes or market data may be stale."}
                onRetry={() => void shell.refetch()}
                isRetrying={shell.isFetching}
              />
            )}

            <main className="mx-auto w-full max-w-content flex-1 p-4 sm:p-6">{children}</main>
          </div>

          <CommandPalette
            key={`${paletteOpen}-${paletteQuery}`}
            open={paletteOpen}
            initialQuery={paletteQuery}
            onClose={() => {
              setPaletteOpen(false);
              setPaletteQuery("");
            }}
          />
          <SignInDialog open={shell.authRequired} />
        </div>
      </TooltipProvider>
    </ShellContext.Provider>
  );
}
