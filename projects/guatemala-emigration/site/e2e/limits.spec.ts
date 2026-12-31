import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";

// Limits and method in the built site (M8, B-107), at a laptop and a phone width.
for (const [w, h] of [
  [1440, 900],
  [375, 812],
] as const) {
  test.describe(`limits at ${w} px`, () => {
    test.use({ viewport: { width: w, height: h } });

    test("shows six limits and thirteen links, each at least 24 px tall, and passes axe", async ({ page }) => {
      await page.goto("/");
      const section = page.getByRole("region", { name: "Limits and method" });
      await expect(section.locator(".limits-list li")).toHaveCount(6);
      const heights = await section
        .locator(".limits-method a")
        .evaluateAll((els) => els.map((el) => el.getBoundingClientRect().height));
      expect(heights).toHaveLength(13);
      expect(Math.min(...heights)).toBeGreaterThanOrEqual(24);
      const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
      expect(overflow).toBeLessThanOrEqual(0);
      const result = await new AxeBuilder({ page }).include("#limits").analyze();
      expect(result.violations).toEqual([]);
    });
  });
}
