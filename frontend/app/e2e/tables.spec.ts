import { expect, test } from "@playwright/test";
import { installMockApi } from "./fixtures/mockApi";

test.describe("DataTable (5,000-row virtualised) & FilterBar", () => {
  test.beforeEach(async ({ page }) => {
    await installMockApi(page);
    await page.goto("/app/gallery");
  });

  test("virtualises 5,000 rows without rendering all rows to DOM, sorts, toggles columns, filters, and exports CSV", async ({
    page,
  }) => {
    await expect(page.getByText(/Showing 5,000 of 5,000 ETF rows/)).toBeVisible();

    // Virtualiser should render only a small window of rows into the DOM (< 100, far below 5,000)
    const renderedRows = await page.locator('tbody tr:not([aria-hidden="true"])').count();
    expect(renderedRows).toBeGreaterThan(5);
    expect(renderedRows).toBeLessThan(80);

    // Sort by Symbol header and verify aria-sort toggles ascending -> descending
    const symbolHeader = page.locator("th", { hasText: "Symbol" });
    await symbolHeader.getByRole("button").click();
    await expect(symbolHeader).toHaveAttribute("aria-sort", "ascending");
    await symbolHeader.getByRole("button").click();
    await expect(symbolHeader).toHaveAttribute("aria-sort", "descending");

    // Column picker hides and restores the TER column
    await page.getByRole("button", { name: "Columns" }).click();
    const terCheckbox = page.getByRole("checkbox", { name: "TER", exact: true });
    await terCheckbox.uncheck();
    await expect(page.locator("th", { hasText: "TER" })).toHaveCount(0);
    await terCheckbox.check();
    await expect(page.locator("th", { hasText: "TER" })).toBeVisible();
    await page.getByRole("button", { name: "Columns" }).click();

    // Filter by category chip + search query
    await page.getByRole("button", { name: "Gold", exact: true }).click();
    await page.getByPlaceholder("Search symbol or ETF name...").fill("GOLDBEES");
    await expect(page.getByText(/Showing 625 of 5,000 ETF rows/)).toBeVisible();

    // Export CSV and verify file download triggers with expected filename and CSV header
    const downloadPromise = page.waitForEvent("download");
    await page.getByRole("button", { name: "CSV" }).click();
    const download = await downloadPromise;
    expect(download.suggestedFilename()).toBe("insider-etf-screener.csv");
    const stream = await download.createReadStream();
    expect(stream).not.toBeNull();
    let csvContent = "";
    for await (const chunk of stream!) {
      csvContent += chunk.toString("utf-8");
    }
    const lines = csvContent.trim().split("\n");
    expect(lines[0]).toContain("Symbol");
    expect(lines[1]).toContain("GOLDBEES");
    expect(lines.length).toBe(626); // header + 625 filtered rows

    // Reset filter restores 5,000 rows
    await page.getByRole("button", { name: /Reset/i }).click();
    await expect(page.getByText(/Showing 5,000 of 5,000 ETF rows/)).toBeVisible();
  });
});
