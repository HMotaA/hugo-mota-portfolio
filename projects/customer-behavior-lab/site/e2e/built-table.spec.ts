import { expect, test } from "@playwright/test";

// M7 A2 (design review finding 7): chapter 7's sources table on a phone. Under 640 px each row stacks (the label, then
// "Value:", "Layer:", "Source:" lines), so no cell is squeezed to one word a line and every file path shows whole, with
// no sideways scroll. At laptop width it stays a table with its header row.
test.describe("M7 A2: chapter 7's sources table", () => {
  test("375 px: each row stacks, nothing is cut or scrolled sideways", async ({ page }) => {
    await page.setViewportSize({ width: 375, height: 812 });
    await page.goto("/built");
    const table = page.locator("table.facts");
    await expect(table).toBeVisible();
    await expect(table.locator("thead")).toBeHidden();
    const check = await page.evaluate(() => {
      const wrap = document.querySelector<HTMLElement>(".tablewrap");
      const t = document.querySelector<HTMLElement>("table.facts");
      const rows = [...document.querySelectorAll<HTMLElement>("table.facts tbody tr")];
      const tw = t?.getBoundingClientRect().width ?? 0;
      return {
        rows: rows.length,
        scrolls: wrap ? wrap.scrollWidth > wrap.clientWidth + 1 : true,
        narrowLabels: rows.filter((r) => (r.querySelector("th")?.getBoundingClientRect().width ?? 0) < 0.8 * tw).length,
        cutPaths: [...document.querySelectorAll<HTMLElement>("table.facts code")].filter((c) => {
          const r = c.getBoundingClientRect();
          const w = wrap?.getBoundingClientRect();
          return !w || r.right > w.right + 1 || c.scrollWidth > c.clientWidth + 1;
        }).length,
        labelled: rows.every((r) => [...r.querySelectorAll("td")].map((d) => getComputedStyle(d, "::before").content).join("|") === '"Value: "|"Layer: "|"Source: "'),
      };
    });
    expect(check.rows).toBeGreaterThan(10);
    expect(check).toMatchObject({ scrolls: false, narrowLabels: 0, cutPaths: 0, labelled: true });
  });

  test("1,440 px: still a table with its header row", async ({ page }) => {
    await page.setViewportSize({ width: 1440, height: 900 });
    await page.goto("/built");
    await expect(page.locator("table.facts thead")).toBeVisible();
    await expect(page.locator("table.facts thead th")).toHaveText(["What", "Value", "Layer", "Source"]);
  });
});
