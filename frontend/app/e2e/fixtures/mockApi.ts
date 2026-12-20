import type { Page } from "@playwright/test";

export interface MockOrder {
  id: string;
  symbol: string;
  amount_inr: string;
  status: string;
  created_at: string;
}

export interface DeferredGate {
  wait: () => Promise<void>;
  release: () => void;
}

export function createGate(): DeferredGate {
  let resolveFn!: () => void;
  const promise = new Promise<void>((resolve) => {
    resolveFn = resolve;
  });
  return {
    wait: () => promise,
    release: () => resolveFn(),
  };
}

export interface MockApiController {
  state: {
    mode: "paper" | "live";
    killSwitch: boolean;
    marketStatus: "closed" | "open" | "decision_window" | "post_cutoff";
    staleData: boolean;
    failShellStatus: boolean;
    requireAuth: boolean;
    validPassword: string;
    orders: MockOrder[];
    ordersGate: DeferredGate | null;
    failOrdersGet: boolean;
    placeOrderGate: DeferredGate | null;
    failNextPlaceOrder: { status: number; detail: string; correlationId: string } | null;
  };
  counters: {
    orderPosts: number;
    ordersGets: number;
    killSwitchPuts: number;
    loginPosts: number;
    idempotencyKeys: string[];
  };
}

export async function installMockApi(
  page: Page,
  overrides: Partial<MockApiController["state"]> = {},
): Promise<MockApiController> {
  const controller: MockApiController = {
    state: {
      mode: "paper",
      killSwitch: false,
      marketStatus: "open",
      staleData: false,
      failShellStatus: false,
      requireAuth: false,
      validPassword: "test-password",
      orders: [
        {
          id: "ORD-1001",
          symbol: "NIFTYBEES",
          amount_inr: "1500",
          status: "FILLED",
          created_at: "2026-11-12T09:35:00Z",
        },
      ],
      ordersGate: null,
      failOrdersGet: false,
      placeOrderGate: null,
      failNextPlaceOrder: null,
      ...overrides,
    },
    counters: {
      orderPosts: 0,
      ordersGets: 0,
      killSwitchPuts: 0,
      loginPosts: 0,
      idempotencyKeys: [],
    },
  };

  await page.route("**/api/v1/auth/login", async (route) => {
    controller.counters.loginPosts += 1;
    const body = route.request().postDataJSON() as { password?: string };
    if (body.password !== controller.state.validPassword) {
      await route.fulfill({
        status: 401,
        headers: { "content-type": "application/json", "x-correlation-id": "corr-login-401" },
        body: JSON.stringify({ detail: "invalid_credentials" }),
      });
      return;
    }
    controller.state.requireAuth = false;
    await route.fulfill({
      status: 200,
      headers: { "content-type": "application/json", "x-correlation-id": "corr-login-ok" },
      body: JSON.stringify({ role: "owner" }),
    });
  });

  await page.route("**/api/v1/shell/status", async (route) => {
    if (controller.state.requireAuth) {
      await route.fulfill({
        status: 401,
        headers: { "content-type": "application/json", "x-correlation-id": "corr-shell-401" },
        body: JSON.stringify({ detail: "login required" }),
      });
      return;
    }
    if (controller.state.failShellStatus) {
      await route.fulfill({
        status: 503,
        headers: { "content-type": "application/json", "x-correlation-id": "corr-shell-503" },
        body: JSON.stringify({ detail: "API unavailable" }),
      });
      return;
    }
    await route.fulfill({
      status: 200,
      headers: { "content-type": "application/json", "x-correlation-id": "corr-shell-ok" },
      body: JSON.stringify({
        mode: controller.state.mode,
        kill_switch: controller.state.killSwitch,
        market_status: controller.state.marketStatus,
        now_ist: "2026-11-12T10:15:00+05:30",
        stale_data: controller.state.staleData,
      }),
    });
  });

  const json = (body: unknown, status = 200) => ({
    status,
    headers: { "content-type": "application/json", "x-correlation-id": "corr-ok" },
    body: JSON.stringify(body),
  });

  const screenRow = (symbol: string, name: string, category: string) => ({
    symbol,
    name,
    category,
    liquidity_warning: false,
    metrics: {
      aum_inr: { value: 210000000000, unit: "inr" },
      expense_ratio_pct: { value: 0.04, unit: "pct" },
      tracking_error: { value: 0.03, unit: "pct" },
      premium_pct: { value: 0.06, unit: "pct" },
      return_1d: { value: -0.3, unit: "pct" },
      return_1m: { value: 1.2, unit: "pct" },
      return_1y: { value: 12.4, unit: "pct" },
      cagr_5y: { value: 14.1, unit: "pct" },
      vol: { value: 11.2, unit: "pct" },
    },
  });

  await page.route("**/api/v1/config", async (route) => {
    if (route.request().method() !== "GET") {
      await route.fallback();
      return;
    }
    await route.fulfill(
      json({
        ui: {
          palette_search_debounce_ms: 0,
          motion_fast_ms: 150,
          motion_base_ms: 220,
          motion_slow_ms: 340,
          hold_confirm_ms: 200,
          recent_etf_limit: 6,
        },
        sip: { monthly_budget_inr: 30000 },
      }),
    );
  });

  await page.route("**/api/v1/calendar**", async (route) => {
    await route.fulfill(
      json([
        { date: "2026-12-01", is_trading_day: true },
        { date: "2026-12-02", is_trading_day: true },
      ]),
    );
  });

  await page.route("**/api/v1/screens", async (route) => {
    await route.fulfill(json({ items: [] }));
  });

  // Least-specific ETF routes first; Playwright serves last matching route (LIFO).
  await page.route("**/api/v1/etfs", async (route) => {
    if (route.request().method() !== "POST") {
      await route.fallback();
      return;
    }
    await route.fulfill(
      json({
        total: 2,
        stale: false,
        items: [
          screenRow("NIFTYBEES", "Nippon India ETF Nifty BeES", "EQUITY"),
          screenRow("GOLDBEES", "Nippon India ETF Gold BeES", "COMMODITY"),
        ],
      }),
    );
  });

  await page.route("**/api/v1/etfs/*", async (route) => {
    const url = new URL(route.request().url());
    const symbol = decodeURIComponent(url.pathname.split("/").pop() ?? "NIFTYBEES");
    await route.fulfill(json(screenRow(symbol, `${symbol} ETF`, "EQUITY")));
  });

  await page.route("**/api/v1/etfs/compare**", async (route) => {
    await route.fulfill(
      json({ items: [screenRow("NIFTYBEES", "Nippon India ETF Nifty BeES", "EQUITY")] }),
    );
  });

  await page.route("**/api/v1/etfs/*/bars**", async (route) => {
    await route.fulfill(
      json({
        items: [
          { date: "2026-12-18", open: "268", high: "270", low: "266", close: "269", volume: 1000 },
          { date: "2026-12-19", open: "269", high: "271", low: "267", close: "270", volume: 1100 },
        ],
      }),
    );
  });

  await page.route("**/api/v1/etfs/*/tracking", async (route) => {
    await route.fulfill(json({ items: [] }));
  });

  await page.route("**/api/v1/etfs/*/basket", async (route) => {
    await route.fulfill(json({ items: [{ symbol: "NIFTYBEES", weight: 0 }] }));
  });

  await page.route("**/api/v1/plans", async (route) => {
    if (route.request().method() !== "GET") {
      await route.fallback();
      return;
    }
    await route.fulfill(
      json([
        {
          id: 1,
          name: "Dip SIP",
          status: "active",
          monthly_budget_inr: 40000,
          allocations: [{ symbol: "NIFTYBEES", target_weight: 1 }],
        },
      ]),
    );
  });

  await page.route("**/api/v1/plans/*/calendar**", async (route) => {
    await route.fulfill(json([{ date: "2026-12-19", trading: true, verdict: "SKIP" }]));
  });

  await page.route("**/api/v1/holdings", async (route) => {
    await route.fulfill(
      json([
        {
          symbol: "NIFTYBEES",
          qty: 10,
          avg_cost: 250,
          invested_inr: 2500,
          market_value_inr: 2680,
          unrealised_inr: 180,
        },
      ]),
    );
  });

  await page.route("**/api/v1/ledger/cash", async (route) => {
    await route.fulfill(json({ balanced: true, carry_inr: 6000, entries: [] }));
  });

  await page.route("**/api/v1/decisions", async (route) => {
    await route.fulfill(
      json([
        { id: "d-1", trading_date: "2026-12-19", verdict: "SKIP", reasons: [{ code: "no_dip" }] },
      ]),
    );
  });

  await page.route("**/api/v1/audit**", async (route) => {
    await route.fulfill(json({ items: [] }));
  });

  await page.route("**/api/v1/ml/**", async (route) => {
    await route.fulfill(json([]));
  });

  await page.route("**/api/v1/search**", async (route) => {
    await route.fulfill({
      status: 200,
      headers: { "content-type": "application/json", "x-correlation-id": "corr-search-ok" },
      body: JSON.stringify({ items: [] }),
    });
  });

  await page.route("**/api/v1/risk/kill-switch", async (route) => {
    controller.counters.killSwitchPuts += 1;
    const payload = route.request().postDataJSON() as { enabled: boolean };
    controller.state.killSwitch = Boolean(payload.enabled);
    await route.fulfill({
      status: 200,
      headers: { "content-type": "application/json", "x-correlation-id": "corr-ks-ok" },
      body: JSON.stringify({ enabled: controller.state.killSwitch }),
    });
  });

  await page.route("**/api/v1/orders", async (route) => {
    if (route.request().method() !== "GET") {
      await route.fallback();
      return;
    }
    controller.counters.ordersGets += 1;
    if (controller.state.ordersGate) {
      const gate = controller.state.ordersGate;
      controller.state.ordersGate = null;
      await gate.wait();
    }
    if (controller.state.failOrdersGet) {
      await route.fulfill({
        status: 503,
        headers: { "content-type": "application/json", "x-correlation-id": "corr-orders-503" },
        body: JSON.stringify({ detail: "Orders query timed out" }),
      });
      return;
    }
    await route.fulfill({
      status: 200,
      headers: { "content-type": "application/json", "x-correlation-id": "corr-orders-ok" },
      body: JSON.stringify(controller.state.orders),
    });
  });

  await page.route("**/api/v1/orders/demo", async (route) => {
    if (route.request().method() === "GET") {
      controller.counters.ordersGets += 1;
      if (controller.state.ordersGate) {
        const gate = controller.state.ordersGate;
        controller.state.ordersGate = null;
        await gate.wait();
      }
      if (controller.state.failOrdersGet) {
        await route.fulfill({
          status: 503,
          headers: { "content-type": "application/json", "x-correlation-id": "corr-orders-503" },
          body: JSON.stringify({ detail: "Orders query timed out" }),
        });
        return;
      }
      await route.fulfill({
        status: 200,
        headers: { "content-type": "application/json", "x-correlation-id": "corr-orders-ok" },
        body: JSON.stringify(controller.state.orders),
      });
      return;
    }

    if (route.request().method() !== "POST") {
      await route.fallback();
      return;
    }

    controller.counters.orderPosts += 1;
    const idem = route.request().headers()["idempotency-key"] ?? "";
    controller.counters.idempotencyKeys.push(idem);

    if (controller.state.placeOrderGate) {
      const gate = controller.state.placeOrderGate;
      controller.state.placeOrderGate = null;
      await gate.wait();
    }

    if (controller.state.failNextPlaceOrder) {
      const fail = controller.state.failNextPlaceOrder;
      controller.state.failNextPlaceOrder = null;
      await route.fulfill({
        status: fail.status,
        headers: { "content-type": "application/json", "x-correlation-id": fail.correlationId },
        body: JSON.stringify({ detail: fail.detail }),
      });
      return;
    }

    const body = route.request().postDataJSON() as { symbol: string; amount_inr: string };
    const created: MockOrder = {
      id: `ORD-${1001 + controller.state.orders.length}`,
      symbol: body.symbol,
      amount_inr: body.amount_inr,
      status: "FILLED",
      created_at: "2026-11-12T09:45:00Z",
    };
    controller.state.orders = [created, ...controller.state.orders];

    await route.fulfill({
      status: 201,
      headers: { "content-type": "application/json", "x-correlation-id": "corr-order-ok" },
      body: JSON.stringify({ order: created }),
    });
  });

  return controller;
}
