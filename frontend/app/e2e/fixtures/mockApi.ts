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
