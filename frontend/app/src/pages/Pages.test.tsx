import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import type { ReactElement } from "react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";
import { ThemeProvider } from "../design-system/ThemeProvider";
import { ToastProvider } from "../design-system/primitives/ToastProvider";
import { BacktestsPage } from "./backtests/BacktestsPage";
import { JournalPage } from "./journal/JournalPage";
import { LedgerPage } from "./ledger/LedgerPage";
import { ModelLabPage } from "./model-lab/ModelLabPage";
import { OverviewPage } from "./overview/OverviewPage";
import { EtfDetailPage } from "./screener/EtfDetailPage";
import { ScreenerPage } from "./screener/ScreenerPage";
import { SipPlanPage } from "./sip-plan/SipPlanPage";

function jsonResponse(body: unknown, status = 200) {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "content-type": "application/json" },
  });
}

type Handler = (url: URL, init?: RequestInit) => Response | Promise<Response>;

function stubApi(handlers: Record<string, Handler>) {
  const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
    const raw = typeof input === "string" ? input : input instanceof URL ? input.href : input.url;
    const url = new URL(raw, "http://localhost");
    const method = (init?.method ?? "GET").toUpperCase();
    const key = `${method} ${url.pathname}`;
    const handler = handlers[key];
    if (!handler) {
      return jsonResponse({ detail: `unhandled ${key}` }, 404);
    }
    return handler(url, init);
  });
  vi.stubGlobal("fetch", fetchMock);
  return fetchMock;
}

function wrap(ui: ReactElement, path = "/") {
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return render(
    <QueryClientProvider client={queryClient}>
      <ThemeProvider>
        <ToastProvider>
          <MemoryRouter initialEntries={[path]}>{ui}</MemoryRouter>
        </ToastProvider>
      </ThemeProvider>
    </QueryClientProvider>,
  );
}

const NIFTYBEES_ROW = {
  symbol: "NIFTYBEES",
  name: "Nippon India ETF Nifty BeES",
  category: "EQUITY",
  liquidity_warning: false,
  metrics: {
    aum_inr: { value: 210000000000, unit: "inr" },
    expense_ratio_pct: { value: 0.04, unit: "pct" },
    tracking_error: { value: 0.03, unit: "pct" },
    premium_pct: { value: 0.06, unit: "pct" },
    return_1m: { value: 1.2, unit: "pct" },
    return_1y: { value: 12.4, unit: "pct" },
    cagr_5y: { value: 14.1, unit: "pct" },
    vol: { value: 11.2, unit: "pct" },
  },
};

afterEach(() => {
  vi.restoreAllMocks();
  vi.useRealTimers();
});

describe("T014 feature pages", () => {
  it("ScreenerPage screens ETFs via POST /etfs and shows a stale banner", async () => {
    stubApi({
      "GET /api/v1/screens": () =>
        jsonResponse({
          items: [
            { id: 1, name: "Low cost index", filters: { categories: ["EQUITY"] }, is_preset: true },
          ],
        }),
      "POST /api/v1/etfs": () =>
        jsonResponse({
          total: 1,
          stale: true,
          last_refresh: "2026-12-19T10:00:00+00:00",
          items: [NIFTYBEES_ROW],
        }),
    });

    wrap(<ScreenerPage />);

    expect(await screen.findByRole("heading", { name: "ETF Screener" })).toBeInTheDocument();
    expect(await screen.findByText("Nippon India ETF Nifty BeES")).toBeInTheDocument();
    expect(screen.getByText(/Metrics are stale/i)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Low cost index" })).toBeInTheDocument();
  });

  it("ScreenerPage posts selected symbols to the SIP basket", async () => {
    const user = userEvent.setup();
    const fetchMock = stubApi({
      "GET /api/v1/screens": () => jsonResponse({ items: [] }),
      "POST /api/v1/etfs": () => jsonResponse({ total: 1, stale: false, items: [NIFTYBEES_ROW] }),
      "POST /api/v1/etfs/NIFTYBEES/basket": () =>
        jsonResponse({ items: [{ symbol: "NIFTYBEES", weight: 0 }] }),
    });

    wrap(<ScreenerPage />);
    await screen.findByText("Nippon India ETF Nifty BeES");

    await user.click(screen.getByRole("checkbox", { name: "Select NIFTYBEES" }));
    await user.click(screen.getByRole("button", { name: /Add to SIP basket/i }));

    await waitFor(() => {
      expect(fetchMock).toHaveBeenCalledWith(
        "/api/v1/etfs/NIFTYBEES/basket",
        expect.objectContaining({ method: "POST" }),
      );
    });
    expect(await screen.findByText(/Added to the SIP basket/i)).toBeInTheDocument();
  });

  it("EtfDetailPage loads live ETF metrics instead of skeleton candles", async () => {
    stubApi({
      "GET /api/v1/etfs/GOLDBEES": () =>
        jsonResponse({
          symbol: "GOLDBEES",
          name: "Nippon India ETF Gold BeES",
          category: "COMMODITY",
          amc: "Nippon",
          isin: "INF204KB17I5",
          status: "active",
          underlying_index: "Gold",
          liquidity_warning: false,
          metrics: {
            aum_inr: { value: 9000000000, unit: "inr" },
            expense_ratio_pct: { value: 0.8, unit: "pct" },
            premium_pct: { value: 0.12, unit: "pct" },
            return_1d: { value: 0.48, unit: "pct" },
          },
        }),
      "GET /api/v1/etfs/GOLDBEES/bars": () =>
        jsonResponse({
          items: [
            {
              date: "2026-12-18",
              open: "62",
              high: "63",
              low: "61.5",
              close: "62.4",
              volume: 1000,
            },
            {
              date: "2026-12-19",
              open: "62.4",
              high: "63.1",
              low: "62",
              close: "62.9",
              volume: 1100,
            },
          ],
        }),
      "GET /api/v1/etfs/GOLDBEES/tracking": () => jsonResponse({ items: [] }),
    });

    wrap(
      <Routes>
        <Route path="/screener/:symbol" element={<EtfDetailPage />} />
      </Routes>,
      "/screener/GOLDBEES",
    );

    expect(
      await screen.findByRole("heading", { name: "Nippon India ETF Gold BeES" }),
    ).toBeInTheDocument();
    expect(screen.queryByText(/Sample candles \(skeleton\)/i)).not.toBeInTheDocument();
    expect(screen.getByRole("button", { name: /Add to basket/i })).toBeInTheDocument();
  });

  it("SipPlanPage lists plans and creates a draft", async () => {
    const user = userEvent.setup();
    let plans: unknown[] = [];
    stubApi({
      "GET /api/v1/plans": () => jsonResponse(plans),
      "POST /api/v1/plans": (_url, init) => {
        const body = JSON.parse(String(init?.body ?? "{}")) as {
          name: string;
          monthly_budget_inr: number;
        };
        plans = [
          {
            id: 7,
            name: body.name,
            status: "draft",
            monthly_budget_inr: body.monthly_budget_inr,
            allocations: [{ symbol: "SMALLCAP", target_weight: 1 }],
          },
        ];
        return jsonResponse(plans[0], 201);
      },
    });

    wrap(<SipPlanPage />);
    expect(await screen.findByText(/No plans yet/i)).toBeInTheDocument();

    await user.clear(screen.getByLabelText(/Name/i));
    await user.type(screen.getByLabelText(/Name/i), "Dip SIP");
    await user.click(screen.getByRole("button", { name: /Create draft/i }));

    expect(await screen.findByText(/Dip SIP/i)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /Activate/i })).toBeInTheDocument();
  });

  it("JournalPage lists decisions and replays one", async () => {
    const user = userEvent.setup();
    stubApi({
      "GET /api/v1/decisions": () =>
        jsonResponse([
          {
            id: "d-1",
            trading_date: "2026-12-19",
            verdict: "BUY",
            reasons: [{ code: "dip" }],
            replay_status: "pending",
          },
        ]),
      "POST /api/v1/decisions/d-1/replay": () => jsonResponse({ status: "matched" }),
    });

    wrap(<JournalPage />);
    expect(await screen.findByText("BUY")).toBeInTheDocument();
    expect(screen.getByText("dip")).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: /Replay/i }));
    expect(await screen.findByText("matched")).toBeInTheDocument();
  });

  it("LedgerPage shows carry, invariant, and holdings", async () => {
    stubApi({
      "GET /api/v1/ledger/cash": () =>
        jsonResponse({
          balanced: true,
          carry_inr: 6000,
          entries: [
            {
              ts: "2026-12-19T10:00:00Z",
              type: "sip",
              symbol: "NIFTYBEES",
              amount_inr: 1500,
              balance_after_inr: 6000,
            },
          ],
        }),
      "GET /api/v1/holdings": () =>
        jsonResponse([
          {
            symbol: "NIFTYBEES",
            qty: 10,
            avg_cost: 250,
            invested_inr: 2500,
            market_value_inr: 2680,
            unrealised_inr: 180,
          },
        ]),
      "GET /api/v1/orders": () =>
        jsonResponse([{ symbol: "NIFTYBEES", qty: 10, status: "filled", spend_inr: 2500 }]),
    });

    wrap(<LedgerPage />);
    expect(await screen.findByRole("heading", { name: "Ledger" })).toBeInTheDocument();
    expect(await screen.findByText("Holds")).toBeInTheDocument();
    expect(screen.getAllByText("NIFTYBEES").length).toBeGreaterThan(0);
  });

  it("ModelLabPage renders the walk-forward leaderboard", async () => {
    stubApi({
      "GET /api/v1/ml/leaderboard": () =>
        jsonResponse([
          {
            model: "logreg",
            mode: "shadow",
            accuracy: 0.61,
            precision: 0.58,
            recall: 0.55,
            f1: 0.56,
            roc_auc: 0.62,
            brier: 0.22,
            n: 40,
          },
        ]),
      "GET /api/v1/config": () =>
        jsonResponse({ ml: { enabled_models: ["logreg"], mode_per_model: { logreg: "shadow" } } }),
      "GET /api/v1/ml/drift": () => jsonResponse({ flags: [] }),
    });

    wrap(<ModelLabPage />);
    expect(await screen.findByRole("heading", { name: "Model Lab" })).toBeInTheDocument();
    expect(await screen.findByText("logreg")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /Run walk-forward/i })).toBeInTheDocument();
  });

  it("BacktestsPage projects a goal corpus from POST /projections", async () => {
    const user = userEvent.setup();
    stubApi({
      "POST /api/v1/projections": () =>
        jsonResponse({
          invested_inr: 2400000,
          required_cagr_for_target: 0.18,
          required_cagr_after_tax_for_target: 0.21,
          disclaimer: "Past performance is not a guarantee.",
          scenarios: [
            {
              cagr: 0.12,
              corpus_inr: 4600000,
              after_tax: { corpus_inr: 4100000, tax_inr: 500000 },
              curve: [{ corpus_inr: 20000 }, { corpus_inr: 4600000 }],
            },
          ],
        }),
    });

    wrap(<BacktestsPage />);
    await user.click(screen.getByRole("tab", { name: /Goal projection/i }));
    await user.click(screen.getByRole("button", { name: /Project/i }));

    expect(await screen.findByText(/CAGR for target, pre-tax/i)).toBeInTheDocument();
    expect(screen.getByText(/Invested/i)).toBeInTheDocument();
  });

  it("OverviewPage shows an empty state when no SIP plan exists", async () => {
    stubApi({
      "GET /api/v1/plans": () => jsonResponse([]),
      "GET /api/v1/holdings": () => jsonResponse([]),
      "GET /api/v1/ledger/cash": () => jsonResponse({ balanced: true, carry_inr: 0, entries: [] }),
      "GET /api/v1/decisions": () => jsonResponse([]),
      "GET /api/v1/audit": () => jsonResponse({ items: [] }),
    });

    wrap(<OverviewPage />);
    expect(await screen.findByText(/Create your SIP plan/i)).toBeInTheDocument();
  });

  it("OverviewPage surfaces carry and the latest decision from the ledger APIs", async () => {
    stubApi({
      "GET /api/v1/plans": () =>
        jsonResponse([
          {
            id: 1,
            name: "Dip SIP",
            status: "active",
            monthly_budget_inr: 40000,
            allocations: [{ symbol: "NIFTYBEES", target_weight: 1 }],
          },
        ]),
      "GET /api/v1/holdings": () =>
        jsonResponse([
          {
            symbol: "NIFTYBEES",
            qty: 10,
            invested_inr: 2500,
            market_value_inr: 2680,
            unrealised_inr: 180,
          },
        ]),
      "GET /api/v1/ledger/cash": () =>
        jsonResponse({ balanced: true, carry_inr: 6000, entries: [] }),
      "GET /api/v1/decisions": () =>
        jsonResponse([
          { id: "d-1", trading_date: "2026-12-19", verdict: "SKIP", reasons: [{ code: "no_dip" }] },
        ]),
      "GET /api/v1/audit": () =>
        jsonResponse({
          items: [
            {
              id: 9,
              ts: "2026-12-19T10:00:00Z",
              event_type: "order.filled",
              entity_id: "o-1",
              correlation_id: "c-1",
            },
          ],
        }),
      "GET /api/v1/plans/1/calendar": () =>
        jsonResponse([{ date: "2026-12-19", trading: true, verdict: "SKIP" }]),
    });

    wrap(<OverviewPage />);
    expect(await screen.findByText("SKIP")).toBeInTheDocument();
    expect(screen.getByText(/This Month Carry/i)).toBeInTheDocument();
  });

  it("SipPlanPage shows daily quota, charges unavailable, and blocks invalid weights", async () => {
    const user = userEvent.setup();
    stubApi({
      "GET /api/v1/plans": () => jsonResponse([]),
      "GET /api/v1/config": () => jsonResponse({ sip: { monthly_budget_inr: 30000 } }),
      "GET /api/v1/calendar": () =>
        jsonResponse([
          { date: "2026-12-01", is_trading_day: true },
          { date: "2026-12-02", is_trading_day: true },
        ]),
    });

    wrap(<SipPlanPage />);
    expect(await screen.findByText(/Daily quota/i)).toBeInTheDocument();
    expect(screen.getByText(/Estimated charges unavailable/i)).toBeInTheDocument();

    const allocations = screen.getByLabelText(/Allocations/i);
    await user.clear(allocations);
    await user.type(allocations, "NIFTYBEES 0.4");
    expect(screen.getByRole("alert")).toHaveTextContent(/Weights must sum to 1/i);
    expect(screen.getByRole("button", { name: /Create draft/i })).toBeDisabled();
  });

  it("EtfDetailPage records the ETF in recently viewed storage", async () => {
    localStorage.clear();
    stubApi({
      "GET /api/v1/etfs/GOLDBEES": () =>
        jsonResponse({
          symbol: "GOLDBEES",
          name: "Nippon India ETF Gold BeES",
          category: "COMMODITY",
          metrics: {},
        }),
      "GET /api/v1/etfs/GOLDBEES/bars": () => jsonResponse({ items: [] }),
      "GET /api/v1/etfs/GOLDBEES/tracking": () => jsonResponse({ items: [] }),
    });

    wrap(
      <Routes>
        <Route path="/screener/:symbol" element={<EtfDetailPage />} />
      </Routes>,
      "/screener/GOLDBEES",
    );

    expect(await screen.findByRole("heading", { name: /Gold BeES/i })).toBeInTheDocument();
    expect(localStorage.getItem("insider.ui.prefs") ?? "").toContain("GOLDBEES");
  });
});
