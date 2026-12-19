import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";

// B-101 (2026-12-19): three cold readers couldn't find "What would my offer do?" from the bar's numbers. A "Chapters"
// button lists all seven numbered names, at every width, by mouse and by keyboard.
const NAMES = [
  "Who are the customers?", "Who says yes?", "Why do they say no? AI personas answer", "Which channel reaches them?",
  "What would my offer do?", "Did the algorithm hold up a year later?", "What's real, what's synthetic?",
];

for (const width of [320, 375, 768, 1024, 1280]) {
  test(`${width} px: the Chapters button is in view, and one click shows all seven names inside the screen`, async ({ page }) => {
    await page.setViewportSize({ width, height: 800 });
    for (const path of ["/", "/persona", "/trust"]) {
      await page.goto(path);
      await page.waitForLoadState("networkidle");
      const nav = page.getByRole("navigation", { name: "Chapters" });
      const button = nav.getByRole("button", { name: "All chapters" });
      const b = await button.boundingBox();
      expect(b, path).not.toBeNull();
      if (!b) continue;
      expect(b.x, path).toBeGreaterThanOrEqual(0);
      expect(b.x + b.width, path).toBeLessThanOrEqual(width + 0.5);
      expect(b.height, path).toBeGreaterThanOrEqual(24);
      await button.click();
      const links = nav.getByRole("list").getByRole("link");
      await expect(links).toHaveText(NAMES.map((n, i) => `${i + 1}. ${n}`));
      for (let i = 0; i < 7; i++) {
        const r = await links.nth(i).boundingBox();
        expect(r, `${path} ${i + 1}`).not.toBeNull();
        if (!r) continue;
        expect(r.x, `${path} ${i + 1}`).toBeGreaterThanOrEqual(0);
        expect(r.x + r.width, `${path} ${i + 1}`).toBeLessThanOrEqual(width + 0.5);
        expect(r.y + r.height, `${path} ${i + 1}`).toBeLessThanOrEqual(800);
      }
      const bar = await page.evaluate(() => {
        const wrap = document.querySelector("nav.chapters .wrap");
        return wrap ? wrap.scrollWidth - wrap.clientWidth : -1;
      });
      expect(bar, `${path}: the bar doesn't scroll with the button in it`).toBeLessThanOrEqual(0);
    }
  });
}

test("by keyboard: Tab to the button, Enter opens, the names follow in tab order, Escape closes and focus returns", async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 800 });
  await page.goto("/types");
  await page.waitForLoadState("networkidle");
  const button = page.getByRole("button", { name: "All chapters" });
  await button.focus();
  await expect(button).toBeFocused();
  const ring = await button.evaluate((el) => getComputedStyle(el).outlineStyle);
  expect(ring).not.toBe("none");
  await page.keyboard.press("Enter");
  await expect(button).toHaveAttribute("aria-expanded", "true");
  await page.keyboard.press("Tab");
  await expect(page.getByRole("link", { name: "1. Who are the customers?" })).toBeFocused();
  await page.keyboard.press("Escape");
  await expect(page.locator("#chapter-menu")).toHaveCount(0);
  await expect(button).toBeFocused();
  await expect(button).toHaveAttribute("aria-expanded", "false");
});

test("choosing a name goes to that chapter and closes the list", async ({ page }) => {
  await page.goto("/types?type=3");
  await page.waitForLoadState("networkidle");
  await page.getByRole("button", { name: "All chapters" }).click();
  await page.getByRole("link", { name: "5. What would my offer do?" }).click();
  await expect(page).toHaveURL(/\/try\?type=3$/);
  await expect(page.locator("#chapter-menu")).toHaveCount(0);
});

test("with the list open there is no serious or critical axe issue", async ({ page }) => {
  await page.goto("/why");
  await page.waitForLoadState("networkidle");
  await page.getByRole("button", { name: "All chapters" }).click();
  const results = await new AxeBuilder({ page }).analyze();
  const bad = results.violations.filter((v) => v.impact === "serious" || v.impact === "critical");
  expect(bad.map((v) => `${v.id}: ${v.nodes.length}`)).toEqual([]);
});
