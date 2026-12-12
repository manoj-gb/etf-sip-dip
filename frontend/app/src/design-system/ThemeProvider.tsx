import { createContext, useCallback, useContext, useEffect, useState, type ReactNode } from "react";
import type { Density, ResolvedTheme, ThemePreference } from "./tokens";

export const UI_PREFS_STORAGE_KEY = "insider.ui.prefs";

interface StoredUiPrefs {
  theme?: ThemePreference;
  density?: Density;
  [key: string]: unknown;
}

interface ThemeContextValue {
  preference: ThemePreference;
  resolvedTheme: ResolvedTheme;
  setPreference: (next: ThemePreference) => void;
  density: Density;
  setDensity: (next: Density) => void;
}

const ThemeContext = createContext<ThemeContextValue | null>(null);

function readStoredPrefs(): StoredUiPrefs {
  try {
    const raw = window.localStorage.getItem(UI_PREFS_STORAGE_KEY);
    if (!raw) return {};
    const parsed: unknown = JSON.parse(raw);
    if (parsed && typeof parsed === "object" && !Array.isArray(parsed)) {
      return parsed as StoredUiPrefs;
    }
    return {};
  } catch {
    return {};
  }
}

function writeStoredPrefs(patch: Partial<StoredUiPrefs>): void {
  try {
    const current = readStoredPrefs();
    window.localStorage.setItem(UI_PREFS_STORAGE_KEY, JSON.stringify({ ...current, ...patch }));
  } catch {
    // Ignore storage failures (e.g., private browsing quota)
  }
}

function isValidThemePreference(value: unknown): value is ThemePreference {
  return value === "dark" || value === "light" || value === "system";
}

function isValidDensity(value: unknown): value is Density {
  return value === "compact" || value === "comfortable";
}

function getSystemTheme(): ResolvedTheme {
  if (typeof window === "undefined" || typeof window.matchMedia !== "function") {
    return "dark";
  }
  return window.matchMedia("(prefers-color-scheme: light)").matches ? "light" : "dark";
}

function applyThemeToDom(theme: ResolvedTheme): void {
  document.documentElement.dataset.theme = theme;
  document.documentElement.style.colorScheme = theme;
}

function applyDensityToDom(density: Density): void {
  document.documentElement.dataset.density = density;
}

export function ThemeProvider({ children }: { children: ReactNode }) {
  const [preference, setPreferenceState] = useState<ThemePreference>(() => {
    const stored = readStoredPrefs().theme;
    return isValidThemePreference(stored) ? stored : "dark";
  });

  const [density, setDensityState] = useState<Density>(() => {
    const stored = readStoredPrefs().density;
    return isValidDensity(stored) ? stored : "compact";
  });

  const [systemTheme, setSystemTheme] = useState<ResolvedTheme>(getSystemTheme);

  const resolvedTheme: ResolvedTheme = preference === "system" ? systemTheme : preference;

  useEffect(() => {
    applyThemeToDom(resolvedTheme);
  }, [resolvedTheme]);

  useEffect(() => {
    if (typeof window.matchMedia !== "function") return;
    const media = window.matchMedia("(prefers-color-scheme: light)");
    const onChange = (event: MediaQueryListEvent) => {
      setSystemTheme(event.matches ? "light" : "dark");
    };
    media.addEventListener("change", onChange);
    return () => media.removeEventListener("change", onChange);
  }, []);

  useEffect(() => {
    applyDensityToDom(density);
  }, [density]);

  const setPreference = useCallback((next: ThemePreference) => {
    setPreferenceState(next);
    writeStoredPrefs({ theme: next });
  }, []);

  const setDensity = useCallback((next: Density) => {
    setDensityState(next);
    writeStoredPrefs({ density: next });
  }, []);

  return (
    <ThemeContext.Provider
      value={{
        preference,
        resolvedTheme,
        setPreference,
        density,
        setDensity,
      }}
    >
      {children}
    </ThemeContext.Provider>
  );
}

export function useTheme(): ThemeContextValue {
  const ctx = useContext(ThemeContext);
  if (!ctx) {
    throw new Error("useTheme must be used within a ThemeProvider");
  }
  return ctx;
}
