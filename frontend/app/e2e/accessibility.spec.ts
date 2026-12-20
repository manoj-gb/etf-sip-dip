import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";
import { installMockApi } from "./fixtures/mockApi";

const ROUTES_TO_AUDIT = [
  { name: "Tokens", path: "/app/" },
  { name: "Gallery", path: "/app/gallery" },
  { name: "Overview", path: "/app/overview" },
  { name: "Screener", path: "/app/screener" },
  { name: "SIP Plan", path: "/app/sip-plan" },
  { name: "Strategy Lab (Locked)", path: "/app/strategy-lab" },
  { name: "Settings", path: "/app/settings" },
  { name: "Action Demo", path: "/app/playground" },
] as const;

test.describe("WCAG 2.1 AA Automated Accessibility Audit (axe-core)", () => {
  for (const route of ROUTES_TO_AUDIT) {
    test(`${route.name} (${route.path}) has 0 critical or serious axe violations in dark & light themes`, async ({
      page,
    }, testInfo) => {
      await installMockApi(page);
      await page.goto(route.path);
      await expect(page.getByRole("heading", { level: 1 })).toBeVisible();

      if (route.path === "/app/settings") {
        await page.getByRole("tab", { name: "Editor" }).click();
        await page.getByRole("button", { name: "Dip rules" }).click();
        await expect(page.getByRole("combobox", { name: "Dip Reference Price" })).toBeVisible();
      }

      // Switch to Light theme explicitly when running under chromium-light project
      if (testInfo.project.name === "chromium-light") {
        await page
          .getByRole("group", { name: "Theme" })
          .getByRole("button", { name: "Light", exact: true })
          .click();
        await expect(page.locator("html")).toHaveAttribute("data-theme", "light");
        await expect(page.locator("html")).not.toHaveClass(/theme-wipe/);
      }

      const results = await new AxeBuilder({ page })
        .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"])
        .analyze();

      const severe = results.violations.filter(
        (v) => v.impact === "critical" || v.impact === "serious",
      );

      expect(
        severe,
        `Accessibility violations on ${route.path} (${testInfo.project.name}):\n${JSON.stringify(
          severe.map((v) => ({
            id: v.id,
            impact: v.impact,
            help: v.help,
            nodes: v.nodes.map((n) => ({ target: n.target, summary: n.failureSummary })),
          })),
          null,
          2,
        )}`,
      ).toEqual([]);
    });
  }
});
