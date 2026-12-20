import { UI_PREFS_STORAGE_KEY } from "../design-system/ThemeProvider";

export interface RecentEtf {
  symbol: string;
  name?: string;
  viewedAt: string;
}

function readPrefs(): Record<string, unknown> {
  try {
    const raw = window.localStorage.getItem(UI_PREFS_STORAGE_KEY);
    if (!raw) return {};
    const parsed: unknown = JSON.parse(raw);
    if (parsed && typeof parsed === "object" && !Array.isArray(parsed)) {
      return parsed as Record<string, unknown>;
    }
    return {};
  } catch {
    return {};
  }
}

export function readRecentEtfs(): RecentEtf[] {
  const raw = readPrefs().recentEtfs;
  if (!Array.isArray(raw)) return [];
  return raw.filter((item): item is RecentEtf => {
    return Boolean(
      item && typeof item === "object" && typeof (item as RecentEtf).symbol === "string",
    );
  });
}

export function rememberRecentEtf(
  entry: { symbol: string; name?: string },
  limit: number,
): RecentEtf[] {
  const symbol = entry.symbol.trim().toUpperCase();
  if (!symbol) return readRecentEtfs();
  const next: RecentEtf[] = [
    { symbol, name: entry.name, viewedAt: new Date().toISOString() },
    ...readRecentEtfs().filter((item) => item.symbol !== symbol),
  ].slice(0, Math.max(1, limit));
  try {
    const prefs = readPrefs();
    window.localStorage.setItem(
      UI_PREFS_STORAGE_KEY,
      JSON.stringify({ ...prefs, recentEtfs: next }),
    );
  } catch {
    // Ignore storage failures; Screener still works without recents.
  }
  return next;
}
