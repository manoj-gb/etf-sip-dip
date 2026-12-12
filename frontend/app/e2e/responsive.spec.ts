import { expect, test } from "@playwright/test";
import { installMockApi } from "./fixtures/mockApi";

const VIEWPORTS = [
  { name: "mobile-320", width: 320, height: 740 },
  { name: "tablet-768", width: 768, height: 900 },
  { name: "laptop-1024", width: 1024, height: 800 },
  { name: "desktop-1440", width: 1440, height: 900 },
] as const;

test.describe("Responsive layout checks (320 / 768 / 1024 / 1440)", () => {
  test("key pages render with no unintended horizontal document overflow", async ({ page }) => {
    await installMockApi(page);

    for (const vp of VIEWPORTS) {
      await page.setViewportSize({ width: vp.width, height: vp.height });
      for (const path of ["/app/overview", "/app/screener", "/app/strategy-lab", "/app/settings"]) {
        await page.goto(path);
        await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
        const overflow = await page.evaluate(
          () => document.documentElement.scrollWidth - document.documentElement.clientWidth,
        );
        expect(
          overflow,
          `Unexpected horizontal overflow (${overflow}px) on ${path} at ${vp.name}`,
        ).toBeLessThanOrEqual(2);
      }
    }
  });
});
