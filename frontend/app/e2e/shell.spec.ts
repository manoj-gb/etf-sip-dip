import { expect, test } from "@playwright/test";
import { installMockApi } from "./fixtures/mockApi";
import { holdToConfirm } from "./hold";

test.describe("App shell, navigation, command palette, and global status", () => {
  test("shows LIVE amber accent, kill switch toggle with explicit release confirmation", async ({
    page,
  }) => {
    const mock = await installMockApi(page, { mode: "live", killSwitch: false });
    await page.goto("/app/");

    await expect(page.getByTestId("mode-badge")).toHaveText("LIVE");
    await expect(page.locator("header")).toHaveClass(/border-warn/);

    // Engage kill switch (single-flight)
    const engageBtn = page.getByRole("button", { name: /Kill switch: Off/i });
    await engageBtn.click();
    await expect(page.getByRole("button", { name: /KILL SWITCH ON/i })).toBeVisible();
    expect(mock.counters.killSwitchPuts).toBe(1);

    // Releasing kill switch requires explicit confirmation; Cancel must NOT send a PUT
    await page.getByRole("button", { name: /KILL SWITCH ON/i }).click();
    await expect(page.getByText(/Release kill switch/i)).toBeVisible();
    await page.getByRole("button", { name: "Cancel" }).click();
    expect(mock.counters.killSwitchPuts).toBe(1);
    await expect(page.getByRole("button", { name: /KILL SWITCH ON/i })).toBeVisible();

    // Confirm release sends PUT and clears badge
    await page.getByRole("button", { name: /KILL SWITCH ON/i }).click();
    await holdToConfirm(page, page.getByRole("button", { name: "Confirm" }));
    await expect(page.getByRole("button", { name: /KILL SWITCH ON/i })).not.toBeVisible();
    expect(mock.counters.killSwitchPuts).toBe(2);
  });

  test("command palette opens on Ctrl+K, filters, and navigates on Enter", async ({ page }) => {
    await installMockApi(page);
    await page.goto("/app/");

    await page.keyboard.press("Control+k");
    const searchInput = page.getByPlaceholder(/Search pages, commands/i);
    await expect(searchInput).toBeFocused();

    const palette = page.getByRole("dialog", { name: "Command palette" });
    for (let i = 0; i < 6; i += 1) {
      await page.keyboard.press("Tab");
      await expect(palette.locator(":focus")).toHaveCount(1);
    }

    await searchInput.fill("Action Demo");
    await page.keyboard.press("Enter");

    await expect(page).toHaveURL(/\/app\/playground$/);
    await expect(
      page.getByRole("heading", { level: 1, name: /Async Action & Order Safety Demo/i }),
    ).toBeVisible();
  });

  test("shows stale banner when shell API fails and recovers on Retry", async ({ page }) => {
    const mock = await installMockApi(page, { failShellStatus: true });
    await page.goto("/app/");

    await expect(page.getByText(/Data may be stale/i)).toBeVisible();
    await expect(page.getByTestId("mode-badge")).toHaveText("UNKNOWN");
    await expect(page.getByRole("button", { name: /Kill switch status unknown/i })).toBeVisible();

    mock.state.failShellStatus = false;
    await page.locator('[role="status"]').getByRole("button", { name: "Retry" }).click();
    await expect(page.getByText(/Data may be stale/i)).not.toBeVisible();
  });

  test("desktop rail collapses and persists; mobile opens bottom-sheet navigation drawer", async ({
    page,
    viewport,
  }) => {
    await installMockApi(page);
    await page.goto("/app/");

    if (viewport && viewport.width < 640) {
      await page.getByRole("button", { name: "Open navigation menu" }).click();
      const drawer = page.getByRole("dialog", { name: "Navigation menu" });
      await expect(drawer).toBeVisible();
      for (let i = 0; i < 8; i += 1) {
        await page.keyboard.press("Tab");
        await expect(drawer.locator(":focus")).toHaveCount(1);
      }
      await drawer.getByRole("link", { name: "Action Demo" }).click();
      await expect(page).toHaveURL(/\/app\/playground$/);
      await expect(drawer).not.toBeVisible();
    } else {
      const toggle = page.getByRole("button", { name: /Collapse navigation rail/i });
      await toggle.click();
      await expect(page.getByRole("button", { name: /Expand navigation rail/i })).toHaveAttribute(
        "aria-expanded",
        "false",
      );

      await page.reload();
      await expect(page.getByRole("button", { name: /Expand navigation rail/i })).toHaveAttribute(
        "aria-expanded",
        "false",
      );
    }
  });
});
