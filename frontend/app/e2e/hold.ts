import type { Locator, Page } from "@playwright/test";

export async function holdToConfirm(page: Page, button: Locator, durationMs = 950): Promise<void> {
  await button.hover();
  await page.mouse.down();
  await page.waitForTimeout(durationMs);
  await page.mouse.up();
}
