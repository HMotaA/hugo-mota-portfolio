import { expect, test } from "@playwright/test";
import { readableShares } from "./step-text";

// The browser's own text size set to 200% (WCAG 1.4.4), which em-based media queries follow (M9). Launch options are
// per worker, so this has its own file.
test.use({
  viewport: { width: 375, height: 667 },
  launchOptions: {
    executablePath: process.env.PW_CHROMIUM || undefined,
    args: ["--blink-settings=defaultFontSize=32"],
  },
});

test("at 375x667 with 200% text every map step's text can be scrolled into view uncovered", async ({ page }) => {
  await page.goto("/");
  await expect(page.locator("svg.map-stage")).toBeVisible();
  expect(await page.evaluate(() => getComputedStyle(document.documentElement).fontSize)).toBe("32px");
  expect(await readableShares(page)).toEqual([1, 1, 1, 1, 1]);
});
