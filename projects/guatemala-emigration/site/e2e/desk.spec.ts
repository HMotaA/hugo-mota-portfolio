import AxeBuilder from "@axe-core/playwright";
import { expect, test } from "@playwright/test";

// The information desk in the built site (M8, B-100), at a laptop and a phone width.
for (const [w, h] of [
  [1440, 900],
  [375, 812],
] as const) {
  test.describe(`desk at ${w} px`, () => {
    test.use({ viewport: { width: w, height: h } });

    test("opens a ticket from the keyboard, shows its answer inside the width, and passes axe", async ({ page }) => {
      await page.goto("/");
      const section = page.getByRole("region", { name: "Ask the study" });
      const tickets = section.locator(".desk-ticket > button");
      await expect(tickets).toHaveCount(12);
      const scan = tickets.nth(5);
      await scan.focus();
      await page.keyboard.press("Enter");
      await expect(scan).toHaveAttribute("aria-expanded", "true");
      const answer = section.locator(".desk-answer");
      await expect(answer).toHaveCount(1);
      await expect(answer.locator(".badge")).toHaveText(["AI-inferred", "Recorded"]);
      const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
      expect(overflow).toBeLessThanOrEqual(0);
      await page.waitForFunction(() => document.getAnimations().every((a) => a.playState !== "running"));
      const result = await new AxeBuilder({ page }).include("#desk").analyze();
      expect(result.violations).toEqual([]);
    });

    test("fits the longest question in at most four lines at 375 px (the UI plan said three; see BUILD-LOG)", async ({ page }) => {
      test.skip(w !== 375, "the phone rule");
      await page.goto("/");
      await expect(page.locator(".desk-question")).toHaveCount(12);
      const lines = await page.locator(".desk-question").evaluateAll((els) =>
        els.map((el) => Math.round(el.getBoundingClientRect().height / parseFloat(getComputedStyle(el).lineHeight))),
      );
      expect(lines).toHaveLength(12);
      expect(Math.max(...lines)).toBeLessThanOrEqual(4);
    });
  });
}
