import { expect, test } from "@playwright/test";

/**
 * Starter full-stack smoke test against a live INSIDER API + PostgreSQL stack.
 * Skipped by default in CI; run locally with:
 *   E2E_LIVE=1 E2E_PASSWORD=<ADMIN_PASSWORD> npm run test:e2e
 */
test.describe("Full-stack live smoke @live", () => {
  test("authenticates via SignInDialog when backend requires login and displays live shell status @live", async ({
    page,
  }) => {
    await page.goto("/app/overview");

    const signInHeading = page.getByRole("heading", { name: "Sign in to INSIDER" });
    if (await signInHeading.isVisible({ timeout: 3000 }).catch(() => false)) {
      const password = process.env.E2E_PASSWORD ?? "";
      test.skip(!password, "Set E2E_PASSWORD to authenticate against live backend");
      await page.getByLabel("Password").fill(password);
      await page.getByRole("button", { name: "Sign in" }).click();
      await expect(signInHeading).not.toBeVisible();
    }

    await expect(page.getByTestId("mode-badge")).toHaveText(/PAPER|LIVE|UNKNOWN/);
    await expect(page.getByRole("heading", { level: 1, name: "Overview" })).toBeVisible();
  });
});
