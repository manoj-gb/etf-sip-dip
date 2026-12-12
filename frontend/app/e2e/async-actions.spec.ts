import { expect, test } from "@playwright/test";
import { createGate, installMockApi } from "./fixtures/mockApi";

test.describe("Async action contract (single-flight, idempotency, freshness)", () => {
  test("rapid double-click sends exactly 1 request, locks width, and shows pending then fresh data", async ({
    page,
  }) => {
    const orderGate = createGate();
    const refetchGate = createGate();
    const mock = await installMockApi(page, { placeOrderGate: orderGate });

    await page.goto("/app/playground");
    await expect(page.getByText("ORD-1001")).toBeVisible();
    await page.evaluate(() => document.fonts.ready);

    const button = page.getByRole("button", { name: /Place paper order/i });
    const idleWidth = (await button.boundingBox())!.width;

    // First click starts request and holds it open deterministically via orderGate
    await button.click();
    const pendingButton = page.getByRole("button", { name: "Placing order..." });
    await expect(pendingButton).toBeVisible();
    await expect(pendingButton).toHaveAttribute("aria-busy", "true");

    // Layout width must not jump between idle and pending labels
    const pendingWidth = (await pendingButton.boundingBox())!.width;
    expect(Math.abs(pendingWidth - idleWidth)).toBeLessThanOrEqual(2);

    // Forced repeat clicks and Enter while pending MUST NOT dispatch a second request
    await pendingButton.click({ force: true });
    await pendingButton.click({ force: true });
    await pendingButton.press("Enter");
    expect(mock.counters.orderPosts).toBe(1);

    // Hold the post-mutation orders refetch open so we deterministically verify "Updating..."
    mock.state.ordersGate = refetchGate;
    orderGate.release();

    await expect(page.getByText("Updating...")).toBeVisible();
    refetchGate.release();

    await expect(page.getByRole("cell", { name: "ORD-1002" })).toBeVisible();
    await expect(page.getByText("Updating...")).not.toBeVisible();
    expect(mock.counters.orderPosts).toBe(1);
  });

  test("slow request displays 'Taking longer than usual' without hanging silently", async ({
    page,
  }) => {
    const slowGate = createGate();
    await installMockApi(page, { placeOrderGate: slowGate });
    await page.goto("/app/playground");

    await page.getByRole("button", { name: /Place paper order/i }).click();
    await expect(page.getByText(/Taking longer than usual/i)).toBeVisible({ timeout: 3000 });

    slowGate.release();
    await expect(page.getByRole("cell", { name: "ORD-1002" })).toBeVisible({ timeout: 4000 });
    await expect(page.getByText(/Taking longer than usual/i)).not.toBeVisible();
  });

  test("500 failure shows inline error + correlation id; Retry reuses exact Idempotency-Key; next order rotates key", async ({
    page,
  }) => {
    const mock = await installMockApi(page, {
      failNextPlaceOrder: {
        status: 500,
        detail: "Simulated broker outage",
        correlationId: "corr-e2e-500",
      },
    });
    await page.goto("/app/playground");

    const placeBtn = page.getByRole("button", { name: /Place paper order/i });
    await placeBtn.click();

    const inlineAlert = page
      .locator('main [role="alert"]')
      .filter({ hasText: "Simulated broker outage" });
    await expect(inlineAlert).toBeVisible();
    await expect(inlineAlert).toContainText("corr-e2e-500");

    // Retry reuses the exact same Idempotency-Key
    await inlineAlert.getByRole("button", { name: "Retry" }).click();
    await expect(page.getByRole("cell", { name: "ORD-1002" })).toBeVisible();
    expect(mock.counters.orderPosts).toBe(2);
    expect(mock.counters.idempotencyKeys[0]).toBeTruthy();
    expect(mock.counters.idempotencyKeys[1]).toBe(mock.counters.idempotencyKeys[0]);

    // A new logical order after success rotates to a fresh key
    await placeBtn.click();
    await expect(page.getByRole("cell", { name: "ORD-1003" })).toBeVisible();
    expect(mock.counters.idempotencyKeys[2]).not.toBe(mock.counters.idempotencyKeys[1]);
  });

  test("failed refetch shows stale banner with last-updated time instead of looking final", async ({
    page,
  }) => {
    const mock = await installMockApi(page);
    await page.goto("/app/playground");
    await expect(page.getByText("ORD-1001")).toBeVisible();

    // Fail GET /orders persistently so TanStack Query retries exhaust and stale state surfaces
    mock.state.failOrdersGet = true;
    await page.getByRole("button", { name: "Refresh" }).click();

    const staleBanner = page.getByText(/Orders list could not refresh/i);
    await expect(staleBanner).toBeVisible({ timeout: 10_000 });
    await expect(page.getByText(/Last updated:/i)).toBeVisible();

    // Recover API and click Retry inside stale banner
    mock.state.failOrdersGet = false;
    await page.locator('main [role="status"]').getByRole("button", { name: "Retry" }).click();
    await expect(staleBanner).not.toBeVisible();
  });

  test("kill switch ON disables order placement and blocks clicks", async ({ page }) => {
    const mock = await installMockApi(page, { killSwitch: true });
    await page.goto("/app/playground");

    const placeBtn = page.getByRole("button", { name: /Place paper order/i });
    await expect(placeBtn).toHaveAttribute("aria-disabled", "true");
    await expect(page.getByText(/disabled while the kill switch is ON/i)).toBeVisible();

    await placeBtn.click({ force: true });
    expect(mock.counters.orderPosts).toBe(0);
  });
});
