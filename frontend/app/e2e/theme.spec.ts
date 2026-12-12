import { expect, test } from "@playwright/test";
import { installMockApi } from "./fixtures/mockApi";

test.describe("Theme, density, and formatting", () => {
  test("defaults to dark theme even when OS prefers light, and renders INR/IST formatting", async ({
    page,
  }) => {
    const errors: string[] = [];
    page.on("console", (msg) => {
      if (msg.type() === "error") errors.push(msg.text());
    });
    page.on("pageerror", (err) => errors.push(err.message));

    await installMockApi(page);
    await page.goto("/app/");

    await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
    await expect(page.getByRole("button", { name: "Dark" })).toHaveAttribute(
      "aria-pressed",
      "true",
    );

    const bg = await page.evaluate(() => getComputedStyle(document.body).backgroundColor);
    expect(bg).toBe("rgb(5, 5, 8)");

    await expect(page.getByText("Rs 1.4 Cr").first()).toBeVisible();
    await expect(page.getByText("Rs 3.2 L").first()).toBeVisible();
    await expect(page.getByText("Rs 12,34,567.89").first()).toBeVisible();
    await expect(page.getByText("▲ +14.82%")).toBeVisible();
    await expect(page.getByText("▼ -0.30%").first()).toBeVisible();
    await expect(page.locator("main").getByText(/IST/)).toBeVisible();

    // No horizontal page overflow at any viewport (including 390px mobile)
    const hasHorizontalOverflow = await page.evaluate(
      () => document.documentElement.scrollWidth > document.documentElement.clientWidth,
    );
    expect(hasHorizontalOverflow).toBe(false);
    expect(errors).toEqual([]);
  });

  test("toggles to light theme and persists across reload with zero dark flash", async ({
    page,
  }) => {
    await installMockApi(page);
    await page.goto("/app/");

    await page.getByRole("button", { name: "Light" }).click();
    await expect(page.locator("html")).toHaveAttribute("data-theme", "light");

    const lightBg = await page.evaluate(() => getComputedStyle(document.body).backgroundColor);
    expect(lightBg).toBe("rgb(243, 244, 246)");

    // Capture the theme attribute at DOMContentLoaded (after pre-paint script, before React paints)
    await page.addInitScript(() => {
      document.addEventListener("DOMContentLoaded", () => {
        (window as unknown as { __themeBeforePaint?: string }).__themeBeforePaint =
          document.documentElement.dataset.theme;
      });
    });

    await page.reload();

    const beforePaint = await page.evaluate(
      () => (window as unknown as { __themeBeforePaint?: string }).__themeBeforePaint,
    );
    expect(beforePaint).toBe("light");
    await expect(page.locator("html")).toHaveAttribute("data-theme", "light");
    await expect(page.getByRole("button", { name: "Light" })).toHaveAttribute(
      "aria-pressed",
      "true",
    );
  });

  test("system mode reacts live to OS color scheme changes", async ({ page }) => {
    await installMockApi(page);
    await page.emulateMedia({ colorScheme: "light" });
    await page.goto("/app/");

    await page.getByRole("button", { name: "System" }).click();
    await expect(page.locator("html")).toHaveAttribute("data-theme", "light");

    await page.emulateMedia({ colorScheme: "dark" });
    await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
  });

  test("density toggle changes rendered table row height and persists", async ({ page }) => {
    await installMockApi(page);
    await page.goto("/app/");

    const firstRow = page.locator("tbody tr").first();
    const compactHeight = await firstRow.evaluate((el) => el.getBoundingClientRect().height);
    expect(Math.round(compactHeight)).toBe(32);

    await page.getByRole("button", { name: "Comfortable (40px)" }).click();
    const comfortableHeight = await firstRow.evaluate((el) => el.getBoundingClientRect().height);
    expect(Math.round(comfortableHeight)).toBe(40);

    await page.reload();
    const persistedHeight = await firstRow.evaluate((el) => el.getBoundingClientRect().height);
    expect(Math.round(persistedHeight)).toBe(40);
  });
});
