import { expect, test } from "@playwright/test";

// A reader who follows a source and comes back, or reloads, finds the place they had left, also when they came by a link
// to a section. Before 2026-12-29 the page went back to its top, or to that section.
// 3,000 px down from the top is the map's last step on a phone, which grows as it comes into view.
for (const [w, h] of [[375, 812], [1280, 800]] as const) {
  for (const [address, down] of [["/", 1500], ["/", 3000], ["/#desk", 1500]] as const) {
    for (const way of ["back", "reload"]) {
      test(`${way} returns to the reader's place at ${w} px, ${down} px down from ${address}`, async ({ page }) => {
        await page.setViewportSize({ width: w, height: h });
        const settled = () => expect(page.locator('[data-load="ready"]')).toHaveCount(5);
        await page.goto(address);
        await settled();
        await page.waitForTimeout(300);
        await page.mouse.move(w / 2, h / 2);
        await page.mouse.wheel(0, down);
        await page.waitForTimeout(500);
        const left = await page.evaluate(() => window.scrollY);
        expect(left).toBeGreaterThan(1000);
        if (way === "reload") await page.reload();
        else {
          await page.evaluate(() => (window.location.href = "/data/tablero.json"));
          await page.waitForURL(/tablero/);
          await page.evaluate(() => window.history.back());
          await page.waitForURL((u) => !u.pathname.includes("tablero"));
        }
        await settled();
        await expect.poll(async () => Math.abs((await page.evaluate(() => window.scrollY)) - left)).toBeLessThanOrEqual(2);
        await page.waitForTimeout(300);
        expect(Math.abs((await page.evaluate(() => window.scrollY)) - left)).toBeLessThanOrEqual(2);
      });
    }
  }
}

test("a reader who scrolls while a reload is loading is left where they are", async ({ page }) => {
  await page.goto("/");
  await expect(page.locator('[data-load="ready"]')).toHaveCount(5);
  await page.mouse.move(300, 300);
  await page.mouse.wheel(0, 3000);
  await page.waitForTimeout(400);
  let release: () => void = () => undefined;
  const held = new Promise<void>((r) => (release = r));
  await page.route(/hallazgos\.json$/, async (route) => {
    await held;
    await route.continue();
  });
  await page.reload();
  await expect(page.locator('[data-load="ready"]')).toHaveCount(4);
  await page.mouse.wheel(0, 100);
  await page.waitForTimeout(400);
  const at = await page.evaluate(() => window.scrollY);
  release();
  await expect(page.locator('[data-load="ready"]')).toHaveCount(5);
  await page.waitForTimeout(300);
  expect(Math.abs((await page.evaluate(() => window.scrollY)) - at)).toBeLessThanOrEqual(2);
});
