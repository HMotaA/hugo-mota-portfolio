import { expect, test } from "@playwright/test";

// On paper (browser check, 2026-12-31): a browser prints no backgrounds, so the board's pale letters stood on white at
// about 2:1, the map's key had lost its colours, and the steps of the map spread over three nearly empty pages.
for (const width of [700, 1280]) {
  test(`printed from ${width} px the board reads, the key keeps its colours and the map's steps stand together`, async ({ page }) => {
    await page.setViewportSize({ width, height: 800 });
    await page.emulateMedia({ media: "print" });
    await page.goto("/");
    await expect(page.locator('main > [data-load="ready"]')).toHaveCount(5);
    const seen = await page.evaluate(() => {
      const style = (s: string) => getComputedStyle(document.querySelector(s) as Element);
      const ink = getComputedStyle(document.body).color;
      const steps = [...document.querySelectorAll<HTMLElement>(".map-steps > li")];
      // What a step holds beyond its own words.
      const empty = steps.map((li) => li.offsetHeight - [...li.children].reduce((sum, el) => sum + (el as HTMLElement).offsetHeight, 0));
      return {
        board: [".board tbody td", ".board tbody th", ".board thead th"].map((s) => style(s).color === ink),
        key: style(".map-legend-swatch").getPropertyValue("print-color-adjust"),
        pin: [style(".map-pin").position, style(".section-nav").position],
        empty: Math.max(...empty) < 120,
        rows: style(".board tbody tr").breakInside,
      };
    });
    expect(seen).toEqual({ board: [true, true, true], key: "exact", pin: ["static", "static"], empty: true, rows: "avoid" });
  });
}

// The width that A4 and Letter leave between a browser's usual margins, and a narrower one (Safari's are wider).
for (const [paper, width] of [["A4", 717], ["Letter", 739], ["A4 with wide margins", 640]] as const) {
  test(`every table fits ${paper}, with the figures and every answer open`, async ({ page }) => {
    await page.setViewportSize({ width, height: 1000 });
    await page.goto("/");
    await expect(page.locator('main > [data-load="ready"]')).toHaveCount(5);
    await page.evaluate(() => document.fonts.ready);
    await page.getByRole("button", { name: "Show the figures as a table" }).click();
    await expect(page.locator("#map-table table")).toHaveCount(5);
    await page.emulateMedia({ media: "print" });
    const over = await page.locator(".table-scroll").evaluateAll((all) =>
      all.map((el) => {
        const edge = el.getBoundingClientRect().right;
        return Math.max(...[...el.querySelectorAll("th, td")].map((cell) => {
          const words = document.createRange();
          words.selectNodeContents(cell);
          return Math.round(words.getBoundingClientRect().right - edge);
        }));
      }),
    );
    expect(over.length).toBeGreaterThanOrEqual(8);
    expect(Math.max(...over)).toBeLessThanOrEqual(0);
  });
}

test("printed as it opens, no row is still turning into place", async ({ page }) => {
  await page.emulateMedia({ media: "print" });
  await page.goto("/");
  await expect(page.locator(".board-row")).toHaveCount(22);
  await expect(page.locator(".manifest-row")).toHaveCount(10);
  const moving = await page.locator(".board-row, .manifest-row > th").evaluateAll((all) => all.filter((el) => getComputedStyle(el).animationName !== "none").length);
  expect(moving).toBe(0);
});
