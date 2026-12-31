import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";

// The short findings in the built site (M8, B-106), at a laptop and a phone width.
for (const [w, h] of [
  [1440, 900],
  [375, 812],
] as const) {
  test.describe(`findings at ${w} px`, () => {
    test.use({ viewport: { width: w, height: h } });

    test("shows six findings and the four-row table inside the width, and passes axe", async ({ page }) => {
      await page.goto("/");
      const section = page.getByRole("region", { name: "What the study found, and how sure" });
      await expect(section.locator("article.finding")).toHaveCount(6);
      const table = section.getByRole("table");
      await expect(table.locator("tbody tr")).toHaveCount(4);
      const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
      expect(overflow).toBeLessThanOrEqual(0);
      const box = await table.boundingBox();
      expect((box?.x ?? -1) + (box?.width ?? Infinity)).toBeLessThanOrEqual(w);
      await page.waitForFunction(() => document.getAnimations().every((a) => a.playState !== "running"));
      const result = await new AxeBuilder({ page }).include("#findings").analyze();
      expect(result.violations).toEqual([]);
    });
  });
}
