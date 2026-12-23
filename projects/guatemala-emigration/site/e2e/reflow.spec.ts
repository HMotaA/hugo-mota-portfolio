import { expect, test } from "@playwright/test";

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
