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
  expect(await readableShares(page)).toEqual([1, 1, 1, 1, 1, 1]);
  const over = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
  expect(over).toBe(0);
});

// Where the map scrolls away it may use the screen's height (map.css); it stayed about 50 px high at 400% zoom (2027-01-01).
for (const [w, h] of [[320, 256], [320, 200], [640, 340]] as const) {
  test(`at ${w}x${h} the map that scrolls away is as large as the screen lets it be`, async ({ page }) => {
    await page.setViewportSize({ width: w, height: h });
    await page.goto("/");
    await expect(page.locator("svg.map-stage")).toBeVisible();
    expect(await page.locator(".map-pin").evaluate((el) => getComputedStyle(el).position)).toBe("static");
    const box = await page.locator("svg.map-stage").boundingBox();
    const room = Math.min(0.8 * h, (box?.width ?? 0) * 0.6);
    expect(box?.height ?? 0).toBeGreaterThanOrEqual(room - 1);
    expect(box?.height ?? 0).toBeLessThanOrEqual(0.8 * h + 1);
  });
}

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

// WCAG 1.4.12: a reader may set this spacing; the wide tables then scroll in their own box, not the page (M9).
const TEXT_SPACING =
  "* { line-height: 1.5 !important; letter-spacing: 0.12em !important; word-spacing: 0.16em !important; }" +
  "p { margin-bottom: 2em !important; }";

test.describe("with a reader's own text spacing", () => {
  // The site's policy (dist/_headers) refuses styles from elsewhere; a browser adds its reader's own all the same.
  test.use({ bypassCSP: true });
  for (const w of [320, 375]) {
    test(`with text spacing at ${w} px the tables scroll in named regions and the page does not`, async ({
      page,
    }) => {
      await page.setViewportSize({ width: w, height: 720 });
      await page.goto("/");
      await expect(page.locator(".findings-table tbody tr")).toHaveCount(4);
      await page.getByRole("button", { name: "Show the figures as a table" }).click();
      await expect(page.locator("#map-table table")).toHaveCount(5);
      await page.addStyleTag({ content: TEXT_SPACING });
      const over = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
      expect(over).toBe(0);
      for (const name of [/^The four associations/, /by department \(/, /by year of leaving/, /^The lines/, /against the 2002 prediction/, /^Municipalities with/]) {
        const region = page.getByRole("region", { name });
        await expect(region.getByRole("table")).toHaveCount(1);
        // Only a table that scrolls takes the focus, which a keyboard needs to scroll it.
        await expect
          .poll(() => region.evaluate((el) => el.scrollWidth > el.clientWidth === (el.getAttribute("tabindex") === "0")))
          .toBe(true);
      }
      // The findings table stacks on phones; the table of years is the one that still scrolls.
      const lines = page.getByRole("region", { name: /^The lines/ });
      expect(await lines.evaluate((el) => el.scrollWidth > el.clientWidth)).toBe(true);
      await lines.focus();
      await expect(lines).toBeFocused();
    });
  }
});
