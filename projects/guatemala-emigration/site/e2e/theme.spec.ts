import { expect, test } from "@playwright/test";

// Light only (Hugo, 2026-12-19): a reader whose system is in dark mode still gets the light page.
test.use({ colorScheme: "dark" });

test("the page stays light under a dark system setting", async ({ page }) => {
  await page.goto("/");
  const bg = await page.evaluate(() => getComputedStyle(document.documentElement).backgroundColor);
  expect(bg).toBe("rgb(249, 250, 252)");
  const scheme = await page.evaluate(() => getComputedStyle(document.documentElement).colorScheme);
  expect(scheme).toBe("light");
});
