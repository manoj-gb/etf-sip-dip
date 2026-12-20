import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { ThemeProvider } from "../../design-system/ThemeProvider";
import { ToastProvider } from "../../design-system/primitives/ToastProvider";
import { holdToConfirm } from "../../test/hold";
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
    vi.useRealTimers();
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
    expect(screen.queryByText(/unable to reach the API/i)).not.toBeInTheDocument();
  });

  it("shows the quote ingest time on a stale-data banner, not the shell fetch time", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue(
        new Response(
          JSON.stringify({
            mode: "paper",
            kill_switch: false,
            market_status: "closed",
            now_ist: "2026-11-12T18:00:00+05:30",
            stale_data: true,
            quotes_updated_at: "2026-01-02T03:30:00+00:00",
          }),
          { status: 200, headers: { "content-type": "application/json" } },
        ),
      ),
    );

    renderShell();
    expect(await screen.findByText(/Quotes or market data may be stale/i)).toBeInTheDocument();
    expect(screen.getByRole("status")).toHaveTextContent(/02 Jan 2026/i);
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

  it("keeps Tab focus inside the command palette while it is open", async () => {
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
    const dialog = await screen.findByRole("dialog", { name: "Command palette" });
    const input = screen.getByPlaceholderText(/search pages/i);
    expect(input).toHaveFocus();

    await user.tab();
    expect(dialog.contains(document.activeElement)).toBe(true);
    await user.tab();
    expect(dialog.contains(document.activeElement)).toBe(true);
    await user.tab({ shift: true });
    expect(dialog.contains(document.activeElement)).toBe(true);
  });

  it("searches ETFs from /api/v1/search and navigates to the detail route", async () => {
    const user = userEvent.setup();
    vi.stubGlobal(
      "fetch",
      vi.fn().mockImplementation((input: RequestInfo | URL) => {
        const url = String(input);
        if (url.includes("/search")) {
          return Promise.resolve(
            new Response(
              JSON.stringify({
                items: [
                  {
                    kind: "etf",
                    id: "NIFTYBEES",
                    label: "NIFTYBEES · Nippon India ETF Nifty 50 BeES",
                    path: "/screener/NIFTYBEES",
                  },
                ],
              }),
              { status: 200, headers: { "content-type": "application/json" } },
            ),
          );
        }
        return Promise.resolve(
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
        );
      }),
    );

    renderShell();
    await screen.findByText("PAPER");

    await user.keyboard("{Control>}k{/Control}");
    const input = await screen.findByPlaceholderText(/search pages/i);
    await user.type(input, "NIFTYBEES");
    expect(await screen.findByRole("option", { name: /NIFTYBEES/i })).toBeInTheDocument();
    await user.keyboard("{Enter}");
    await waitFor(() => {
      expect(screen.queryByPlaceholderText(/search pages/i)).not.toBeInTheDocument();
    });
  });

  it("ignores a slower stale search response after a newer query", async () => {
    const user = userEvent.setup();
    vi.stubGlobal(
      "fetch",
      vi.fn().mockImplementation((input: RequestInfo | URL) => {
        const url = String(input);
        if (url.includes("/search")) {
          const q = new URL(url, "http://localhost").searchParams.get("q") ?? "";
          if (q === "N") {
            return new Promise<Response>((resolve) => {
              window.setTimeout(
                () =>
                  resolve(
                    new Response(JSON.stringify({ items: [] }), {
                      status: 200,
                      headers: { "content-type": "application/json" },
                    }),
                  ),
                40,
              );
            });
          }
          return Promise.resolve(
            new Response(
              JSON.stringify({
                items: [
                  {
                    kind: "etf",
                    id: "NIFTYBEES",
                    label: "NIFTYBEES · Nippon India ETF Nifty 50 BeES",
                    path: "/screener/NIFTYBEES",
                  },
                ],
              }),
              { status: 200, headers: { "content-type": "application/json" } },
            ),
          );
        }
        return Promise.resolve(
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
        );
      }),
    );

    renderShell();
    await screen.findByText("PAPER");
    await user.keyboard("{Control>}k{/Control}");
    const input = await screen.findByPlaceholderText(/search pages/i);
    await user.type(input, "NIFTYBEES");
    expect(await screen.findByRole("option", { name: /NIFTYBEES/i })).toBeInTheDocument();
    await new Promise((resolve) => window.setTimeout(resolve, 80));
    expect(screen.getByRole("option", { name: /NIFTYBEES/i })).toBeInTheDocument();
  });

  it("refetches shell status after a failed kill-switch write", async () => {
    const user = userEvent.setup();
    let statusGets = 0;
    vi.stubGlobal(
      "fetch",
      vi.fn().mockImplementation((input: RequestInfo | URL) => {
        const url = String(input);
        if (url.includes("/risk/kill-switch")) {
          return Promise.resolve(
            new Response(JSON.stringify({ detail: "timeout" }), {
              status: 500,
              headers: { "content-type": "application/json" },
            }),
          );
        }
        if (url.includes("/shell/status")) {
          statusGets += 1;
          return Promise.resolve(
            new Response(
              JSON.stringify({
                mode: "paper",
                kill_switch: statusGets > 1,
                market_status: "closed",
                now_ist: "2026-11-12T18:00:00+05:30",
                stale_data: false,
              }),
              { status: 200, headers: { "content-type": "application/json" } },
            ),
          );
        }
        return Promise.resolve(new Response("{}", { status: 200 }));
      }),
    );

    renderShell();
    await screen.findByText("PAPER");
    await user.click(screen.getByRole("button", { name: /Kill switch: Off/i }));
    await waitFor(() => {
      expect(statusGets).toBeGreaterThan(1);
    });
    expect(await screen.findByRole("button", { name: /KILL SWITCH ON/i })).toBeInTheDocument();
  });

  it("releases the kill switch with a fresh Idempotency-Key after a failed engage", async () => {
    const user = userEvent.setup();
    let killOn = false;
    const keys: string[] = [];
    vi.stubGlobal(
      "fetch",
      vi.fn().mockImplementation((input: RequestInfo | URL, init?: RequestInit) => {
        const url = String(input);
        if (url.includes("/risk/kill-switch")) {
          const headers = init?.headers as Record<string, string> | undefined;
          const key = headers?.["Idempotency-Key"] ?? "";
          keys.push(key);
          const body = JSON.parse(String(init?.body ?? "{}")) as { enabled?: boolean };
          if (body.enabled) {
            killOn = true;
            return Promise.resolve(
              new Response(JSON.stringify({ detail: "timeout" }), {
                status: 500,
                headers: { "content-type": "application/json" },
              }),
            );
          }
          if (keys[0] && key === keys[0]) {
            return Promise.resolve(
              new Response(JSON.stringify({ enabled: true }), {
                status: 200,
                headers: { "content-type": "application/json" },
              }),
            );
          }
          killOn = false;
          return Promise.resolve(
            new Response(JSON.stringify({ enabled: false }), {
              status: 200,
              headers: { "content-type": "application/json" },
            }),
          );
        }
        return Promise.resolve(
          new Response(
            JSON.stringify({
              mode: "paper",
              kill_switch: killOn,
              market_status: "closed",
              now_ist: "2026-11-12T18:00:00+05:30",
              stale_data: false,
            }),
            { status: 200, headers: { "content-type": "application/json" } },
          ),
        );
      }),
    );

    renderShell();
    await screen.findByText("PAPER");
    await user.click(screen.getByRole("button", { name: /Kill switch: Off/i }));
    await user.click(await screen.findByRole("button", { name: /KILL SWITCH ON/i }));
    await holdToConfirm(screen.getByRole("button", { name: "Confirm" }));
    await waitFor(() => {
      expect(screen.getByRole("button", { name: /Kill switch: Off/i })).toBeInTheDocument();
    });
    expect(keys.length).toBeGreaterThanOrEqual(2);
    expect(keys[1]).not.toBe(keys[0]);
  });

  it("keeps decision hits whose path matches a visible Journal command", async () => {
    const user = userEvent.setup();
    vi.stubGlobal(
      "fetch",
      vi.fn().mockImplementation((input: RequestInfo | URL) => {
        const url = String(input);
        if (url.includes("/search")) {
          return Promise.resolve(
            new Response(
              JSON.stringify({
                items: [
                  {
                    kind: "decision",
                    id: "dec-journal-1",
                    label: "2026-11-10 BUY",
                    path: "/journal",
                  },
                ],
              }),
              { status: 200, headers: { "content-type": "application/json" } },
            ),
          );
        }
        return Promise.resolve(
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
        );
      }),
    );

    renderShell();
    await screen.findByText("PAPER");
    await user.keyboard("{Control>}k{/Control}");
    await user.type(await screen.findByPlaceholderText(/search pages/i), "Journal");
    expect(await screen.findByRole("option", { name: /2026-11-10 BUY/i })).toBeInTheDocument();
  });

  it("debounces command-palette remote search", async () => {
    const user = userEvent.setup();
    let searchCalls = 0;
    vi.stubGlobal(
      "fetch",
      vi.fn().mockImplementation((input: RequestInfo | URL) => {
        const url = String(input);
        if (url.includes("/config") && !url.includes("/config/")) {
          return Promise.resolve(
            new Response(JSON.stringify({ ui: { palette_search_debounce_ms: 200 } }), {
              status: 200,
              headers: { "content-type": "application/json" },
            }),
          );
        }
        if (url.includes("/search")) {
          searchCalls += 1;
          return Promise.resolve(
            new Response(JSON.stringify({ items: [] }), {
              status: 200,
              headers: { "content-type": "application/json" },
            }),
          );
        }
        return Promise.resolve(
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
        );
      }),
    );

    renderShell();
    await screen.findByText("PAPER");
    await user.keyboard("{Control>}k{/Control}");
    const input = await screen.findByPlaceholderText(/search pages/i);
    await user.type(input, "N");
    expect(searchCalls).toBe(0);
    await waitFor(() => {
      expect(searchCalls).toBeGreaterThan(0);
    });
  });

  it("does not retry a failed engage from the kill-switch release dialog", async () => {
    const user = userEvent.setup();
    let killOn = false;
    const bodies: boolean[] = [];
    vi.stubGlobal(
      "fetch",
      vi.fn().mockImplementation((input: RequestInfo | URL, init?: RequestInit) => {
        const url = String(input);
        if (url.includes("/risk/kill-switch")) {
          const body = JSON.parse(String(init?.body ?? "{}")) as { enabled?: boolean };
          bodies.push(Boolean(body.enabled));
          if (body.enabled) {
            killOn = true;
            return Promise.resolve(
              new Response(JSON.stringify({ detail: "timeout" }), {
                status: 500,
                headers: { "content-type": "application/json" },
              }),
            );
          }
          killOn = false;
          return Promise.resolve(
            new Response(JSON.stringify({ enabled: false }), {
              status: 200,
              headers: { "content-type": "application/json" },
            }),
          );
        }
        return Promise.resolve(
          new Response(
            JSON.stringify({
              mode: "paper",
              kill_switch: killOn,
              market_status: "closed",
              now_ist: "2026-11-12T18:00:00+05:30",
              stale_data: false,
            }),
            { status: 200, headers: { "content-type": "application/json" } },
          ),
        );
      }),
    );

    renderShell();
    await screen.findByText("PAPER");
    await user.click(screen.getByRole("button", { name: /Kill switch: Off/i }));
    await user.click(await screen.findByRole("button", { name: /KILL SWITCH ON/i }));
    const retry = screen.queryByRole("button", { name: "Retry" });
    if (retry) {
      await user.click(retry);
    } else {
      await holdToConfirm(screen.getByRole("button", { name: "Confirm" }));
    }
    await waitFor(() => {
      expect(screen.getByRole("button", { name: /Kill switch: Off/i })).toBeInTheDocument();
    });
    expect(bodies.at(-1)).toBe(false);
  });

  it("shows Off after a successful release even if status refetch fails", async () => {
    const user = userEvent.setup();
    let released = false;
    vi.stubGlobal(
      "fetch",
      vi.fn().mockImplementation((input: RequestInfo | URL) => {
        const url = String(input);
        if (url.includes("/risk/kill-switch")) {
          released = true;
          return Promise.resolve(
            new Response(JSON.stringify({ enabled: false }), {
              status: 200,
              headers: { "content-type": "application/json" },
            }),
          );
        }
        if (url.includes("/shell/status") && released) {
          return Promise.resolve(
            new Response(JSON.stringify({ detail: "unavailable" }), {
              status: 503,
              headers: { "content-type": "application/json" },
            }),
          );
        }
        return Promise.resolve(
          new Response(
            JSON.stringify({
              mode: "paper",
              kill_switch: true,
              market_status: "closed",
              now_ist: "2026-11-12T18:00:00+05:30",
              stale_data: false,
            }),
            { status: 200, headers: { "content-type": "application/json" } },
          ),
        );
      }),
    );

    renderShell();
    await user.click(await screen.findByRole("button", { name: /KILL SWITCH ON/i }));
    await holdToConfirm(screen.getByRole("button", { name: "Confirm" }));
    await waitFor(() => {
      expect(screen.getByRole("button", { name: /Kill switch: Off/i })).toBeInTheDocument();
    });
  });

  it("shows On after a successful engage even if status refetch fails", async () => {
    const user = userEvent.setup();
    let engaged = false;
    vi.stubGlobal(
      "fetch",
      vi.fn().mockImplementation((input: RequestInfo | URL) => {
        const url = String(input);
        if (url.includes("/risk/kill-switch")) {
          engaged = true;
          return Promise.resolve(
            new Response(JSON.stringify({ enabled: true }), {
              status: 200,
              headers: { "content-type": "application/json" },
            }),
          );
        }
        if (url.includes("/shell/status") && engaged) {
          return Promise.resolve(
            new Response(JSON.stringify({ detail: "unavailable" }), {
              status: 503,
              headers: { "content-type": "application/json" },
            }),
          );
        }
        return Promise.resolve(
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
        );
      }),
    );

    renderShell();
    await screen.findByText("PAPER");
    await user.click(screen.getByRole("button", { name: /Kill switch: Off/i }));
    await waitFor(() => {
      expect(screen.getByRole("button", { name: /KILL SWITCH ON/i })).toBeInTheDocument();
    });
  });

  it("closes the kill-switch release dialog after a successful Retry", async () => {
    const user = userEvent.setup();
    let killOn = true;
    let releaseAttempts = 0;
    vi.stubGlobal(
      "fetch",
      vi.fn().mockImplementation((input: RequestInfo | URL) => {
        const url = String(input);
        if (url.includes("/risk/kill-switch")) {
          releaseAttempts += 1;
          if (releaseAttempts === 1) {
            return Promise.resolve(
              new Response(JSON.stringify({ detail: "timeout" }), {
                status: 500,
                headers: { "content-type": "application/json" },
              }),
            );
          }
          killOn = false;
          return Promise.resolve(
            new Response(JSON.stringify({ enabled: false }), {
              status: 200,
              headers: { "content-type": "application/json" },
            }),
          );
        }
        return Promise.resolve(
          new Response(
            JSON.stringify({
              mode: "paper",
              kill_switch: killOn,
              market_status: "closed",
              now_ist: "2026-11-12T18:00:00+05:30",
              stale_data: false,
            }),
            { status: 200, headers: { "content-type": "application/json" } },
          ),
        );
      }),
    );

    renderShell();
    await user.click(await screen.findByRole("button", { name: /KILL SWITCH ON/i }));
    await holdToConfirm(screen.getByRole("button", { name: "Confirm" }));
    await waitFor(() => expect(screen.getByRole("button", { name: "Retry" })).toBeInTheDocument());
    await user.click(screen.getByRole("button", { name: "Retry" }));
    await waitFor(() => {
      expect(screen.queryByText(/Release kill switch/i)).not.toBeInTheDocument();
    });
  });
});
