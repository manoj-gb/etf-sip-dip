import { expect, test } from "@playwright/test";
import { installMockApi } from "./fixtures/mockApi";

test.describe("Financial & ML Charts", () => {
  test("renders PriceChart canvas, switches timeframes, toggles View as table, and survives live theme switch with zero console errors", async ({
    page,
  }) => {
    const errors: string[] = [];
    page.on("console", (msg) => {
      if (msg.type() === "error") errors.push(msg.text());
    });
    page.on("pageerror", (err) => errors.push(err.message));

    await installMockApi(page);
    await page.goto("/app/gallery");

    // PriceChart mounts a canvas inside lightweight-charts
    const priceSection = page.getByRole("region", { name: "NIFTYBEES — Daily OHLCV" });
    await expect(priceSection).toBeVisible();
    await expect(priceSection.locator("canvas").first()).toBeVisible();

    // Timeframe switcher updates aria-pressed state
    const tf1M = priceSection.getByRole("button", { name: "1M", exact: true });
    await tf1M.click();
    await expect(tf1M).toHaveAttribute("aria-pressed", "true");

    // "View as table" reveals accessible tabular fallback and toggles back to chart
    const toggleBtn = priceSection.getByRole("button", { name: "View as table" });
    await toggleBtn.click();
    await expect(
      priceSection.getByRole("table", { name: "NIFTYBEES — Daily OHLCV data table" }),
    ).toBeVisible();
    await expect(priceSection.getByRole("button", { name: "View as chart" })).toBeVisible();
    await priceSection.getByRole("button", { name: "View as chart" }).click();
    await expect(priceSection.locator("canvas").first()).toBeVisible();

    // Calibration and EquityCurve charts also support View as table
    const equitySection = page.getByRole("region", { name: "Dip SIP vs Baseline Equity Curve" });
    await equitySection.getByRole("button", { name: "View as table" }).click();
    await expect(equitySection.getByRole("table")).toBeVisible();

    // Switch theme live (dark <-> light) and verify no console errors or crashes
    const html = page.locator("html");
    const initialTheme = await html.getAttribute("data-theme");
    await page
      .getByRole("group", { name: "Theme" })
      .getByRole("button", { name: initialTheme === "dark" ? "Light" : "Dark", exact: true })
      .click();
    const nextTheme = await html.getAttribute("data-theme");
    expect(nextTheme).not.toBe(initialTheme);

    expect(errors).toEqual([]);
  });
});
