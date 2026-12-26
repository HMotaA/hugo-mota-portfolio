import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";

// The manifest in the built site (M8, B-098), at a laptop and a phone width.
for (const [w, h] of [
  [1440, 900],
  [375, 812],
] as const) {
  test.describe(`manifest at ${w} px`, () => {
    test.use({ viewport: { width: w, height: h } });

    test("shows 10 groups and 3 size bands inside the width, labels on at most two lines, no axe violations", async ({
      page,
    }) => {
      await page.goto("/");
      const section = page.getByRole("region", { name: "Who left", exact: true });
      await section.scrollIntoViewIfNeeded();
      await expect(section.locator(".manifest tbody tr")).toHaveCount(10);
      await expect(section.locator(".size-warning tbody tr")).toHaveCount(3);
      const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
      expect(overflow).toBeLessThanOrEqual(0);
      const lines = await section.locator(".manifest tbody th").evaluateAll((els) =>
        els.map((el) => {
          const s = getComputedStyle(el);
          const inner = el.clientHeight - parseFloat(s.paddingTop) - parseFloat(s.paddingBottom);
          return Math.round(inner / parseFloat(s.lineHeight));
        }),
      );
      expect(Math.max(...lines)).toBeLessThanOrEqual(2);
      await page.waitForFunction(() => document.getAnimations().every((a) => a.playState !== "running"));
      const result = await new AxeBuilder({ page }).include("#manifest").analyze();
      expect(result.violations).toEqual([]);
    });
  });
}
