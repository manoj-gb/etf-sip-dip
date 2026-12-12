import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { ThemeProvider, UI_PREFS_STORAGE_KEY, useTheme } from "./ThemeProvider";

function ThemeProbe() {
  const { preference, resolvedTheme, setPreference, density, setDensity } = useTheme();
  return (
    <div>
      <span data-testid="pref">{preference}</span>
      <span data-testid="resolved">{resolvedTheme}</span>
      <span data-testid="density">{density}</span>
      <button type="button" onClick={() => setPreference("light")}>
        Light
      </button>
      <button type="button" onClick={() => setPreference("dark")}>
        Dark
      </button>
      <button type="button" onClick={() => setPreference("system")}>
        System
      </button>
      <button type="button" onClick={() => setDensity("comfortable")}>
        Comfortable
      </button>
    </div>
  );
}

function mockMatchMedia(initialLight: boolean) {
  let matches = initialLight;
  const listeners = new Set<(event: MediaQueryListEvent) => void>();

  const mql = {
    get matches() {
      return matches;
    },
    media: "(prefers-color-scheme: light)",
    onchange: null,
    addEventListener: (_: string, cb: (event: MediaQueryListEvent) => void) => listeners.add(cb),
    removeEventListener: (_: string, cb: (event: MediaQueryListEvent) => void) =>
      listeners.delete(cb),
    addListener: vi.fn(),
    removeListener: vi.fn(),
    dispatchEvent: vi.fn(),
  } as unknown as MediaQueryList;

  vi.stubGlobal("matchMedia", vi.fn().mockReturnValue(mql));

  return {
    setLight(nextLight: boolean) {
      matches = nextLight;
      listeners.forEach((cb) => cb({ matches: nextLight } as MediaQueryListEvent));
    },
  };
}

describe("ThemeProvider", () => {
  beforeEach(() => {
    localStorage.clear();
    document.documentElement.removeAttribute("data-theme");
    document.documentElement.removeAttribute("data-density");
    vi.restoreAllMocks();
  });

  it("defaults to dark theme and compact density when storage is empty", () => {
    mockMatchMedia(true); // even if OS prefers light, default preference is dark
    render(
      <ThemeProvider>
        <ThemeProbe />
      </ThemeProvider>,
    );

    expect(screen.getByTestId("pref")).toHaveTextContent("dark");
    expect(screen.getByTestId("resolved")).toHaveTextContent("dark");
    expect(screen.getByTestId("density")).toHaveTextContent("compact");
    expect(document.documentElement.dataset.theme).toBe("dark");
    expect(document.documentElement.dataset.density).toBe("compact");
  });

  it("persists theme and density preferences to localStorage without clobbering sibling keys", async () => {
    mockMatchMedia(false);
    localStorage.setItem(UI_PREFS_STORAGE_KEY, JSON.stringify({ railExpanded: true }));
    const user = userEvent.setup();

    render(
      <ThemeProvider>
        <ThemeProbe />
      </ThemeProvider>,
    );

    await user.click(screen.getByRole("button", { name: "Light" }));
    await user.click(screen.getByRole("button", { name: "Comfortable" }));

    expect(screen.getByTestId("pref")).toHaveTextContent("light");
    expect(screen.getByTestId("resolved")).toHaveTextContent("light");
    expect(document.documentElement.dataset.theme).toBe("light");
    expect(document.documentElement.dataset.density).toBe("comfortable");

    const stored = JSON.parse(localStorage.getItem(UI_PREFS_STORAGE_KEY) ?? "{}");
    expect(stored).toEqual({
      railExpanded: true,
      theme: "light",
      density: "comfortable",
    });
  });

  it("follows OS preference dynamically when set to system", async () => {
    const media = mockMatchMedia(true);
    const user = userEvent.setup();

    render(
      <ThemeProvider>
        <ThemeProbe />
      </ThemeProvider>,
    );

    await user.click(screen.getByRole("button", { name: "System" }));
    expect(screen.getByTestId("resolved")).toHaveTextContent("light");
    expect(document.documentElement.dataset.theme).toBe("light");

    media.setLight(false);
    expect(await screen.findByTestId("resolved")).toHaveTextContent("dark");
    expect(document.documentElement.dataset.theme).toBe("dark");
  });

  it("recovers safely when localStorage contains malformed JSON", () => {
    mockMatchMedia(false);
    localStorage.setItem(UI_PREFS_STORAGE_KEY, "{not valid json");

    render(
      <ThemeProvider>
        <ThemeProbe />
      </ThemeProvider>,
    );

    expect(screen.getByTestId("pref")).toHaveTextContent("dark");
    expect(screen.getByTestId("resolved")).toHaveTextContent("dark");
  });
});
