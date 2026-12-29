import AxeBuilder from "@axe-core/playwright";
import { expect, type Page, test } from "@playwright/test";

/** Waits until no CSS animation is running (the board's rows flip once on load; axe reads them after). */
async function settled(page: Page): Promise<void> {
  await page.waitForFunction(() => document.getAnimations().every((a) => a.playState !== "running"));
}

// The departures board in the built site (M8, B-095), at a laptop and a phone width.
for (const [w, h] of [
  [1440, 900],
  [375, 812],
] as const) {
  test.describe(`departures board at ${w} px`, () => {
    test.use({ viewport: { width: w, height: h } });

    test("shows 22 rows, Huehuetenango first, inside the width, with no axe violations", async ({ page }) => {
      await page.goto("/");
      const table = page.getByRole("table", { name: "Departures: households with someone who left in 2008 to 2018 and was still abroad, by department" });
      await expect(table).toBeVisible();
      await expect(table.locator("tbody tr")).toHaveCount(22);
      await expect(table.locator("tbody tr").first().locator("th")).toHaveText("Huehuetenango");
      const box = await table.boundingBox();
      expect((box?.x ?? 0) + (box?.width ?? 0)).toBeLessThanOrEqual(w);
      const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
      expect(overflow).toBeLessThanOrEqual(0);
      await settled(page);
      const result = await new AxeBuilder({ page }).include("#board").analyze();
      expect(result.violations).toEqual([]);
    });

    // The flip is stopped at five moments, so the result does not depend on when axe happens to read the page (M10).
    test("keeps its contrast at every moment of the flip", async ({ page }) => {
      await page.goto("/");
      await expect(page.locator("tbody tr.board-row")).toHaveCount(22);
      for (const ms of [100, 300, 500, 700, 900]) {
        const flipping = await page.evaluate((at) => {
          const rows = [...document.querySelectorAll("tr.board-row")].flatMap((r) => r.getAnimations());
          for (const a of rows) {
            a.pause();
            a.currentTime = at;
          }
          return rows.filter((a) => (a.effect?.getComputedTiming().progress ?? 0) % 1 !== 0).length;
        }, ms);
        expect(flipping, `rows mid-flip at ${ms} ms`).toBeGreaterThan(0);
        const result = await new AxeBuilder({ page }).include("#board").withRules(["color-contrast"]).analyze();
        expect(result.violations.map((v) => v.nodes.map((n) => n.target)), `at ${ms} ms`).toEqual([]);
      }
    });

    test("fits the longest name on one line and shows the count column only on wide screens", async ({ page }) => {
      await page.goto("/");
      const name = page.getByRole("rowheader", { name: "Quetzaltenango" });
      await expect(name).toBeVisible();
      const fits = await name.evaluate((el) => el.scrollWidth <= el.clientWidth);
      expect(fits).toBe(true);
      const count = page.locator("th.board-count");
      if (w < 600) await expect(count).toBeHidden();
      else await expect(count).toBeVisible();
    });
  });
}

test.describe("departures board, reduced motion", () => {
  test.use({ viewport: { width: 1440, height: 900 }, reducedMotion: "reduce" });

  test("rows show their final state at once", async ({ page }) => {
    await page.goto("/");
    const row = page.locator("tbody tr.board-row").last();
    await expect(row).toBeVisible();
    expect(await row.evaluate((el) => getComputedStyle(el).animationName)).toBe("none");
  });
});
