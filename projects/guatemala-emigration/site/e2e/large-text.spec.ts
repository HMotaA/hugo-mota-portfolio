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
  expect(await readableShares(page)).toEqual([1, 1, 1, 1, 1, 1]);
});

// The board from 125% and the manifest at 200% used to widen the page (M9).
for (const size of [16, 20, 24, 32]) {
  for (const width of [320, 375]) {
    test(`at ${width} px with ${size} px text the page does not scroll sideways`, async ({ playwright, baseURL }) => {
      const browser = await playwright.chromium.launch({
        executablePath: process.env.PW_CHROMIUM || undefined,
        args: [`--blink-settings=defaultFontSize=${size}`],
      });
      try {
        const page = await browser.newPage({ baseURL, viewport: { width, height: 812 } });
        await page.goto("/");
        await expect(page.locator("table.board tbody tr")).toHaveCount(22);
        await expect(page.locator(".manifest tbody tr")).toHaveCount(10);
        await expect(page.locator("article.finding")).toHaveCount(6);
        await expect(page.locator(".desk-ticket")).toHaveCount(12);
        await page.getByRole("button", { name: "Show the figures as a table" }).click();
        const m = await page.evaluate(() => {
          const wide = document.documentElement.clientWidth;
          const captions = [...document.querySelectorAll(".scroll-caption")].map((c) => c.getBoundingClientRect());
          const readable = captions.filter((c) => c.left >= 0 && c.right <= wide).length;
          return { over: document.documentElement.scrollWidth - wide, captions: captions.length, readable };
        });
        // The board, the manifest and its size table, the findings, and the map's five tables.
        expect(m).toEqual({ over: 0, captions: 9, readable: 9 });
      } finally {
        await browser.close();
      }
    });
  }
}
