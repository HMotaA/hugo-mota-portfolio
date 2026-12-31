import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";

// The first line under the title (M10, proposal C) against the board and the file the site serves.
interface Tablero {
  nacional: { porcentaje: number };
  departamentos: { nombre: string; porcentaje: number }[];
}

for (const [w, h] of [
  [320, 720],
  [390, 844],
  [1280, 800],
] as const) {
  test(`at ${w} px the lead numbers match the served data and the board's first row`, async ({ page }) => {
    await page.setViewportSize({ width: w, height: h });
    await page.goto("/");
    const board = (await (await page.request.get("/data/tablero.json")).json()) as Tablero;
    const top = board.departamentos.toSorted((a, b) => b.porcentaje - a.porcentaje)[0];
    const line = page.locator("header .lead-numbers");
    await expect(line).toBeInViewport({ ratio: 1 });
    await expect(line).toContainText(`${top?.porcentaje.toFixed(2) ?? "?"}% of households in ${top?.nombre ?? "?"} had`);
    await expect(line).toContainText(`; all published municipalities: ${board.nacional.porcentaje.toFixed(2)}%. Both are probably too low.`);
    const first = page.locator("table.board tbody tr").first();
    await expect(first).toContainText(top?.nombre ?? "?");
    await expect(first).toContainText(`${top?.porcentaje.toFixed(2) ?? "?"}%`);
    expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0);
    await page.waitForFunction(() => document.getAnimations().every((a) => a.playState !== "running"));
    expect((await new AxeBuilder({ page }).include("header").analyze()).violations).toEqual([]);
  });
}

test("the lead numbers show while the board's data is still on its way", async ({ page }) => {
  await page.route(/tablero\.json$/, () => undefined);
  await page.goto("/");
  await expect(page.locator("header .lead-numbers")).toContainText("all published municipalities: ");
  await expect(page.getByText("Loading departures")).toBeVisible();
});

// 2026-12-30: the limit was 360 px, half the screen. Hugo chose a first line that ends "Both are probably too low."; it
// takes one line more here and puts the panel at 365 px.
test("with the lead numbers the board's dark panel starts by the middle of a 1280x720 screen", async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 720 });
  await page.goto("/");
  await expect(page.locator("table.board tbody tr")).toHaveCount(22);
  await page.evaluate(() => document.fonts.ready);
  const top = await page.locator("table.board thead").evaluate((el) => el.getBoundingClientRect().top);
  expect(top).toBeLessThanOrEqual(366);
});

// 664 px is a phone with its browser bars, 844 px the whole screen: without the lead numbers the same rows showed.
// 2026-12-30: the limits were 4, 4 and 9 rows. Hugo chose the longer texts, which say that both figures are probably too
// low and that earlier emigration is a weak guide, and accepted one row less.
for (const [w, h, rows] of [
  [375, 667, 3],
  [390, 664, 3],
  [390, 844, 8],
] as const) {
  test(`at ${w}x${h} the opening sentence and ${rows} rows of the board show at first`, async ({ page }) => {
    await page.setViewportSize({ width: w, height: h });
    await page.emulateMedia({ reducedMotion: "reduce" });
    await page.goto("/");
    await expect(page.locator("table.board tbody tr")).toHaveCount(22);
    await page.evaluate(() => document.fonts.ready);
    const seen = await page.evaluate(() => {
      const whole = (el: Element) => el.getBoundingClientRect().bottom <= window.innerHeight;
      return {
        sentence: whole(document.querySelector("header .lede") as Element),
        rows: [...document.querySelectorAll("table.board tbody tr")].filter(whole).length,
      };
    });
    expect(seen.sentence).toBe(true);
    expect(seen.rows).toBeGreaterThanOrEqual(rows);
  });
}
