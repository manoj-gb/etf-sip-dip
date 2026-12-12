import { expect, test } from "@playwright/test";
import { installMockApi } from "./fixtures/mockApi";

test("app loads at /app/ with no console errors", async ({ page }) => {
  const errors: string[] = [];
  page.on("console", (msg) => {
    if (msg.type() === "error") errors.push(msg.text());
  });
  page.on("pageerror", (err) => errors.push(err.message));

  await installMockApi(page);
  await page.goto("/app/");

  await expect(page.getByRole("heading", { level: 1, name: "INSIDER" })).toBeVisible();
  await expect(page.getByRole("link", { name: /current console/i }).first()).toHaveAttribute(
    "href",
    "/",
  );
  expect(errors).toEqual([]);
});
