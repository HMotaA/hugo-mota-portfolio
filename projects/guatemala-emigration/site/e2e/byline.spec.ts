import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";

// The first screen's byline (M10, proposal B), at the narrowest, phone and laptop widths.
for (const [w, h] of [
  [320, 720],
  [390, 844],
  [1280, 800],
] as const) {
  test(`at ${w} px the byline shows on the first screen and its link reaches the method from the keyboard`, async ({ page }) => {
    await page.setViewportSize({ width: w, height: h });
    await page.goto("/");
    await expect(page.locator("table.board tbody tr")).toHaveCount(22);
    const byline = page.locator("header .byline");
    await expect(byline).toBeInViewport({ ratio: 1 });
    expect(await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)).toBeLessThanOrEqual(0);
    await page.waitForFunction(() => document.getAnimations().every((a) => a.playState !== "running"));
    expect((await new AxeBuilder({ page }).include("header").analyze()).violations).toEqual([]);
    // The skip link is the first Tab stop, the byline's link the second.
    await page.keyboard.press("Tab");
    await page.keyboard.press("Tab");
    await expect(byline.getByRole("link", { name: "Method" })).toBeFocused();
    await page.keyboard.press("Enter");
    await expect(page.getByRole("heading", { name: "Limits and method" })).toBeInViewport();
  });
}

test("with the byline the board still fills half of a 1280x720 screen", async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 720 });
  await page.goto("/");
  await expect(page.locator("table.board tbody tr")).toHaveCount(22);
  await page.evaluate(() => document.fonts.ready);
  const top = await page.locator("table.board").evaluate((el) => el.getBoundingClientRect().top);
  expect(top).toBeLessThanOrEqual(360);
});

// At 375 px the byline takes a line less in Inter than in the fallback face, so the page jumped (layout shift 0.17)
// until index.html preloaded Inter with the display face.
test("at 375 px nothing jumps when the fonts arrive", async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 812 });
  await page.addInitScript(() => {
    const seen = window as unknown as { shift: number };
    seen.shift = 0;
    new PerformanceObserver((list) => {
      for (const e of list.getEntries()) seen.shift += (e as unknown as { value: number }).value;
    }).observe({ type: "layout-shift", buffered: true });
  });
  await page.goto("/");
  await expect(page.locator(".desk-ticket")).toHaveCount(12);
  await page.evaluate(() => document.fonts.ready);
  await page.waitForTimeout(300);
  expect(await page.evaluate(() => (window as unknown as { shift: number }).shift)).toBeLessThan(0.05);
});

test("on a phone with its bars the byline is one line, and the opening sentence stays on the first screen", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 664 });
  await page.goto("/");
  await page.evaluate(() => document.fonts.ready);
  const byline = page.locator("header .byline");
  const lines = await byline.evaluate((el) => el.getBoundingClientRect().height / parseFloat(getComputedStyle(el).lineHeight));
  expect(Math.round(lines)).toBe(1);
  await expect(byline).toHaveText(/^By Hugo Mota, Senior Product Manager\./);
  await expect(byline.getByRole("link", { name: "Method" })).toBeInViewport({ ratio: 1 });
  await expect(page.locator("header .lede")).toBeInViewport({ ratio: 1 });
});
