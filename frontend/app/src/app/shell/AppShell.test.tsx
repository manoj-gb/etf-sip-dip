import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { ThemeProvider } from "../../design-system/ThemeProvider";
import { ToastProvider } from "../../design-system/primitives/ToastProvider";
import { AppShell } from "./AppShell";

function renderShell(initialPath = "/") {
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return render(
    <QueryClientProvider client={queryClient}>
      <ThemeProvider>
        <ToastProvider>
          <MemoryRouter initialEntries={[initialPath]}>
            <AppShell>
              <div>Page Body</div>
            </AppShell>
          </MemoryRouter>
        </ToastProvider>
      </ThemeProvider>
    </QueryClientProvider>,
  );
}

describe("AppShell", () => {
  beforeEach(() => {
    localStorage.clear();
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("renders PAPER badge, market status, IST clock, and all 9 rail items", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        new Response(
          JSON.stringify({
            mode: "paper",
            kill_switch: false,
            market_status: "open",
            now_ist: "2026-11-12T10:15:00+05:30",
            stale_data: false,
          }),
          { status: 200, headers: { "content-type": "application/json" } },
        ),
      ),
    );

    renderShell();

    expect(await screen.findByText("Open")).toBeInTheDocument();
    expect(screen.getByText("PAPER")).toBeInTheDocument();
    expect(screen.getByText(/IST/)).toBeInTheDocument();

    for (const label of [
      "Overview",
      "Screener",
      "SIP Plan",
      "Journal",
      "Ledger",
      "Model Lab",
      "Backtests",
      "Strategy Lab",
      "Settings",
    ]) {
      expect(screen.getByRole("link", { name: new RegExp(label, "i") })).toBeInTheDocument();
    }
  });

  it("displays persistent LIVE amber treatment, red KILL SWITCH ON badge, and stale banner", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        new Response(
          JSON.stringify({
            mode: "live",
            kill_switch: true,
            market_status: "decision_window",
            now_ist: "2026-11-12T15:05:00+05:30",
            stale_data: true,
          }),
          { status: 200, headers: { "content-type": "application/json" } },
        ),
      ),
    );

    renderShell();

    expect(await screen.findByText("LIVE")).toBeInTheDocument();
    expect(screen.getByText(/KILL SWITCH ON/i)).toBeInTheDocument();
    expect(screen.getByRole("status")).toHaveTextContent(/stale/i);
  });

  it("does not claim PAPER or kill switch off when shell status failed to load", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(new Response("upstream unavailable", { status: 500 })),
    );

    renderShell();

    expect(await screen.findByText(/Data may be stale/i)).toBeInTheDocument();
    expect(screen.getByTestId("mode-badge")).toHaveTextContent("UNKNOWN");
    expect(screen.getByRole("button", { name: /Kill switch status unknown/i })).toBeInTheDocument();
    expect(screen.queryByText("PAPER")).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /Kill switch: Off/i })).not.toBeInTheDocument();
  });

  it("opens command palette on Ctrl+K, filters commands, and closes on Escape", async () => {
    const user = userEvent.setup();
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        new Response(
          JSON.stringify({
            mode: "paper",
            kill_switch: false,
            market_status: "closed",
            now_ist: "2026-11-12T18:00:00+05:30",
            stale_data: false,
          }),
          { status: 200, headers: { "content-type": "application/json" } },
        ),
      ),
    );

    renderShell();
    await screen.findByText("PAPER");

    await user.keyboard("{Control>}k{/Control}");
    const input = await screen.findByPlaceholderText(/search pages/i);
    expect(input).toHaveFocus();

    await user.type(input, "Screener");
    expect(screen.getByRole("option", { name: /Screener/i })).toBeInTheDocument();

    await user.keyboard("{Escape}");
    await waitFor(() => {
      expect(screen.queryByPlaceholderText(/search pages/i)).not.toBeInTheDocument();
    });
  });
});
