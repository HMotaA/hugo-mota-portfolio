import { expect, test } from "@playwright/test";

// Option A of the chapter headings (2026-12-19): each h1 states the chapter's answer. A longer heading pushed chapter 5's
// fan below the fold (its wave waits until the chart is in view), so no chapter heading may run past three lines.
const PATHS = ["/", "/types", "/persona", "/why", "/try", "/trust", "/built"];

for (const width of [375, 1280]) {
  test(`${width} px: every chapter heading is at most three lines`, async ({ page }) => {
    await page.setViewportSize({ width, height: 720 });
    for (const path of PATHS) {
      await page.goto(`${path}?type=9&seed=42`);
      await expect(page.locator("h1")).toBeVisible();
      const lines = await page.locator("h1").evaluate((h) => h.getBoundingClientRect().height / parseFloat(getComputedStyle(h).lineHeight));
      expect(lines, path).toBeLessThanOrEqual(3.05);
    }
  });
}
