import { expect, test } from "@playwright/test";
import { installMockApi } from "./fixtures/mockApi";

test.describe("006.1 console craft flows", () => {
  test("search expands, theme switches, and recently viewed records an ETF", async ({ page }) => {
    await installMockApi(page);
    await page.goto("/app/screener");
    await expect(page.getByRole("heading", { level: 1, name: "ETF Screener" })).toBeVisible();

    await page.getByRole("button", { name: /^Search/i }).click();
    const expanded = page.getByRole("searchbox", { name: /Search pages, ETFs, commands/i });
    await expect(expanded).toBeFocused();
    await expanded.press("Escape");
    await expect(page.getByRole("button", { name: /^Search/i })).toBeVisible();

    await page.getByRole("group", { name: "Theme" }).getByRole("button", { name: "Light" }).click();
    await expect(page.locator("html")).toHaveAttribute("data-theme", "light");

    await page.getByRole("link", { name: /Nippon India ETF Nifty BeES/i }).click();
    await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
    await page.getByRole("link", { name: /Back to Screener/i }).click();
    await expect(page.getByLabel("Recently viewed ETFs")).toContainText("NIFTYBEES");
  });

  test("command palette matches a mistyped page name and SIP shows charges before create", async ({
    page,
  }) => {
    await installMockApi(page);
    await page.goto("/app/");
    await page.keyboard.press("Control+k");
    await page.getByPlaceholder(/Search pages, commands/i).fill("Settngs");
    await expect(page.getByRole("option", { name: /Settings/i })).toBeVisible();
    await page.keyboard.press("Escape");

    await page.goto("/app/sip-plan");
    await expect(page.getByRole("heading", { level: 1, name: "SIP Plan" })).toBeVisible();
    await expect(page.getByText(/Daily quota/i)).toBeVisible();
    await expect(page.getByText(/Estimated charges unavailable/i)).toBeVisible();
  });
});
