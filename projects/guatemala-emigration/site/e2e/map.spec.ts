import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";

// The scroll map in the built site (M8, B-087), at a laptop and a phone width.
for (const [w, h] of [
  [1440, 900],
  [375, 812],
] as const) {
  test.describe(`scroll map at ${w} px`, () => {
    test.use({ viewport: { width: w, height: h } });

    test("loads, switches steps on scroll, keeps the page inside the width, and passes axe", async ({ page }) => {
      await page.goto("/");
      const stage = page.locator("svg.map-stage");
      await expect(stage).toBeVisible();
      await expect(page.locator("path.map-department")).toHaveCount(22);
      await expect(page.locator(".map-flights")).toHaveCount(0);
      await page.locator('.map-steps > li[data-step="2"] p').scrollIntoViewIfNeeded();
      await page.mouse.wheel(0, h / 3);
      await expect(page.locator(".map-flights")).toHaveCount(1);
      await expect(page.locator('.map-steps > li[aria-current="step"]')).toHaveAttribute("data-step", "2");
      await expect(stage).toBeInViewport();
      const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
      expect(overflow).toBeLessThanOrEqual(0);
      const result = await new AxeBuilder({ page }).analyze();
      expect(result.violations).toEqual([]);
    });

    test("rail labels read at a size of at least 11 px", async ({ page }) => {
      await page.goto("/");
      await page.locator('.map-steps > li[data-step="2"] p').scrollIntoViewIfNeeded();
      await page.mouse.wheel(0, h / 3);
      const label = page.locator("text.map-rail-label").last();
      await expect(label).toHaveText("No year");
      const box = await label.boundingBox();
      expect(box?.height ?? 0).toBeGreaterThanOrEqual(11);
      const svg = await page.locator("svg.map-stage").boundingBox();
      expect((box?.x ?? 0) + (box?.width ?? 0)).toBeLessThanOrEqual((svg?.x ?? 0) + (svg?.width ?? 0) + 0.5);
    });
  });
}

test("the figures table opens from the button", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("button", { name: "Show the figures as a table" }).click();
  await expect(page.getByRole("table")).toHaveCount(3);
  await expect(page.getByRole("rowheader", { name: "Huehuetenango" })).toBeVisible();
});

for (const [w, h] of [
  [1440, 900],
  [375, 812],
] as const) {
  test(`the gap map step at ${w} px: municipalities, hatch, legend, no overflow, axe`, async ({ page }) => {
    await page.setViewportSize({ width: w, height: h });
    await page.goto("/");
    await page.locator('.map-steps > li[data-step="5"] p').scrollIntoViewIfNeeded();
    await page.mouse.wheel(0, h / 3);
    await expect(page.locator('.map-steps > li[aria-current="step"]')).toHaveAttribute("data-step", "5");
    await expect(page.locator("path.map-municipality")).toHaveCount(331);
    await expect(page.locator('path.map-municipality[data-clase="hidden"]')).toHaveCount(17);
    await expect(page.locator(".map-legend-gap > li")).toHaveCount(4);
    await expect(page.locator("svg.map-stage")).toBeInViewport();
    const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
    expect(overflow).toBeLessThanOrEqual(0);
    const result = await new AxeBuilder({ page }).analyze();
    expect(result.violations).toEqual([]);
  });
}

test("the gap legend lays out like the band legend, with no list markers", async ({ page }) => {
  await page.goto("/");
  await page.locator('.map-steps > li[data-step="5"] p').scrollIntoViewIfNeeded();
  await page.mouse.wheel(0, 300);
  const style = await page
    .locator(".map-legend-gap")
    .evaluate((el) => [getComputedStyle(el).listStyleType, getComputedStyle(el).display]);
  expect(style).toEqual(["none", "flex"]);
});
