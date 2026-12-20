import { expect, test } from "@playwright/test";
import { holdToConfirm } from "./hold";
import { installMockApi } from "./fixtures/mockApi";

test.describe("Phase 5: Navigation skeletons, Strategy Lab lock, keyboard nav, safety confirmations, and 401 sign-in", () => {
  test("navigates module skeletons, shows locked Strategy Lab progress, and enforces typed live-mode confirmation", async ({
    page,
  }) => {
    await installMockApi(page);
    await page.goto("/app/overview");
    await expect(page.getByRole("heading", { level: 1, name: "Overview" })).toBeVisible();

    // Strategy Lab locked state shows progress bar & prerequisites instead of blank screen
    await page.goto("/app/strategy-lab");
    await expect(page.getByRole("heading", { level: 1, name: "Strategy Lab" })).toBeVisible();
    await expect(page.getByText("LOCKED", { exact: true })).toBeVisible();
    const progress = page.getByRole("progressbar", { name: /Strategy Lab unlock progress/i });
    await expect(progress).toHaveAttribute("aria-valuenow", "140000");
    await expect(page.getByText(/Prerequisites Checklist/i)).toBeVisible();

    // Settings Live Checklist requires exact typed phrase "ENABLE LIVE"
    await page.goto("/app/settings");
    await expect(page.getByRole("heading", { level: 1, name: "Settings" })).toBeVisible();
    await page.getByRole("button", { name: "Enable live mode" }).click();
    const confirmLive = page.getByRole("button", { name: "Confirm live mode" });
    await expect(confirmLive).toHaveAttribute("aria-disabled", "true");

    await page.getByLabel("Type ENABLE LIVE to confirm").fill("ENABLE LIVE");
    await expect(confirmLive).not.toHaveAttribute("aria-disabled", "true");
    await holdToConfirm(page, confirmLive);
    await expect(page.getByText(/Live mode confirmation previewed/i)).toBeVisible();
  });

  test("keyboard navigation operates Screener filters and table rows to open ETF Detail", async ({
    page,
  }) => {
    await installMockApi(page);
    await page.goto("/app/screener");
    await expect(page.getByRole("heading", { level: 1, name: "ETF Screener" })).toBeVisible();

    // Search + Escape clears query
    const search = page.getByRole("searchbox");
    await search.fill("GOLD");
    await expect(search).toHaveValue("GOLD");
    await search.press("Escape");
    await expect(search).toHaveValue("");

    // Focus first table row, ArrowDown to second row, Enter opens ETF detail page
    const firstRow = page.locator('tbody tr[data-row-index="0"]');
    await firstRow.focus();
    await page.keyboard.press("ArrowDown");
    await page.keyboard.press("Enter");
    await expect(page).toHaveURL(/\/app\/screener\/[A-Z0-9-]+$/);
    await expect(page.getByRole("link", { name: /Back to Screener/i })).toBeVisible();
  });

  test("opens SignInDialog on 401, surfaces bad-password error + correlation id, and unlocks shell on valid sign-in", async ({
    page,
  }) => {
    const mock = await installMockApi(page, {
      requireAuth: true,
      validPassword: "operator-pass",
    });

    await page.goto("/app/overview");
    await expect(page.getByRole("heading", { name: "Sign in to INSIDER" })).toBeVisible();
    // Stale banner must NOT mask a 401 login prompt
    await expect(page.getByText(/Data may be stale/i)).not.toBeVisible();

    // Wrong password shows inline error + correlation id
    await page.getByLabel("Password").fill("wrong-pass");
    await page.getByRole("button", { name: "Sign in" }).click();
    await expect(page.getByText(/invalid_credentials/i)).toBeVisible();
    await expect(page.getByText(/corr-login-401/)).toBeVisible();

    // Correct password authenticates, closes modal, and refreshes shell status
    await page.getByLabel("Password").fill("operator-pass");
    await page.getByRole("button", { name: "Sign in" }).click();
    await expect(page.getByRole("heading", { name: "Sign in to INSIDER" })).not.toBeVisible();
    await expect(page.getByTestId("mode-badge")).toHaveText("PAPER");
    expect(mock.counters.loginPosts).toBe(2);
  });
});
