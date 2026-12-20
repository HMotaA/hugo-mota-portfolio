import { expect, test } from "@playwright/test";

// Keyboard entry and target sizes in the built site (M8, B-108), at the phone width where they are smallest.
test.use({ viewport: { width: 375, height: 812 } });

test("the first Tab stop is the skip link, and it shows on focus", async ({ page }) => {
  await page.goto("/");
  await page.keyboard.press("Tab");
  const skip = page.getByRole("link", { name: "Skip to the content" });
  await expect(skip).toBeFocused();
  const box = await skip.boundingBox();
  expect(box?.y ?? -1).toBeGreaterThanOrEqual(0);
});

test("section links, plain buttons and source links are each at least 24 px tall", async ({ page }) => {
  await page.goto("/");
  await expect(page.locator(".finding-source a")).toHaveCount(6);
  await expect(page.locator('#map button[aria-controls="map-table"]')).toBeVisible();
  const heights = await page
    .locator('nav a, #map button[aria-controls="map-table"], .finding-source a')
    .evaluateAll((els) => els.map((el) => el.getBoundingClientRect().height));
  expect(heights).toHaveLength(13);
  expect(Math.min(...heights)).toBeGreaterThanOrEqual(24);
  const button = await page.locator('#map button[aria-controls="map-table"]').boundingBox();
  expect(button?.height ?? 0).toBeGreaterThanOrEqual(44);
});
