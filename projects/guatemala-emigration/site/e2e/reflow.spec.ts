import { expect, test } from "@playwright/test";
import { readableShares } from "./step-text";

// WCAG 2.2 reflow (1.4.10) at 320 CSS px (B-112): no sideways scroll, and the board stays inside the page margins.
test.use({ viewport: { width: 320, height: 720 } });

test("the page fits a 320 px screen with the board inside the margins", async ({ page }) => {
  await page.goto("/");
  await page.evaluate(() => document.fonts.ready);
  await expect(page.locator("table.board tbody tr")).toHaveCount(22);
  const m = await page.evaluate(() => {
    const main = document.querySelector("main") as HTMLElement;
    const box = main.getBoundingClientRect();
    const pad = parseFloat(getComputedStyle(main).paddingRight);
    const board = (document.querySelector("table.board") as HTMLElement).getBoundingClientRect();
    return {
      over: document.documentElement.scrollWidth - document.documentElement.clientWidth,
      boardRight: board.right,
      contentRight: box.right - pad,
    };
  });
  expect(m.over).toBe(0);
  expect(m.boardRight).toBeLessThanOrEqual(m.contentRight + 0.5);
});

// 320x256 is a 1280x1024 screen at 400% zoom: a pinned map would cover every step there (M9).
test("at 320x256 every map step's text can be scrolled into view uncovered", async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 256 });
  await page.goto("/");
  await expect(page.locator("svg.map-stage")).toBeVisible();
  expect(await readableShares(page)).toEqual([1, 1, 1, 1, 1]);
  const over = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
  expect(over).toBe(0);
});

for (const [w, h] of [
  [375, 667],
  [375, 812],
  [812, 375],
  [1280, 800],
] as const) {
  test(`at ${w}x${h} with normal text the map stays pinned`, async ({ page }) => {
    await page.setViewportSize({ width: w, height: h });
    await page.goto("/");
    await expect(page.locator("svg.map-stage")).toBeVisible();
    expect(await page.locator(".map-pin").evaluate((el) => getComputedStyle(el).position)).toBe("sticky");
  });
}
