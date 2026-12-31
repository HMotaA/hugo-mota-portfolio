import { expect, test } from "@playwright/test";

// Keyboard entry and target sizes in the built site (M8, B-108; the footer trail added in B-110), at the phone width
// where they are smallest.
test.use({ viewport: { width: 375, height: 812 } });

test("the first Tab stop is the skip link, and it shows on focus", async ({ page }) => {
  await page.goto("/");
  const skip = page.getByRole("link", { name: "Skip to the content" });
  // The page draws its links after the load event: a Tab before that finds nothing (35 of 700 tries on a busy Mac).
  await expect(skip).toBeAttached();
  await page.keyboard.press("Tab");
  await expect(skip).toBeFocused();
  const box = await skip.boundingBox();
  expect(box?.y ?? -1).toBeGreaterThanOrEqual(0);
});

for (const width of [320, 375, 768, 1280]) {
  // The design system's target is 44 px (target-min); 24 px is only the WCAG 2.5.8 floor (M10). Links inside a sentence
  // are exempt, as in WCAG.
  test(`at ${width} px every link and button outside a sentence is a 44 px target, and no two overlap`, async ({ page }) => {
    await page.setViewportSize({ width, height: 812 });
    await page.goto("/");
    await expect(page.locator(".finding-source a")).toHaveCount(6);
    await expect(page.locator(".desk-ticket")).toHaveCount(12);
    await expect(page.locator('#map button[aria-controls="map-table"]')).toBeVisible();
    await page.evaluate(() => document.fonts.ready);
    const targets = await page.locator("a[href], button").evaluateAll((els) =>
      els
        .filter((el) => {
          const around = (el.parentElement?.textContent ?? "").trim().length;
          return !(el.tagName === "A" && el.parentElement?.tagName === "P" && around > (el.textContent ?? "").trim().length);
        })
        .map((el) => {
          const r = el.getBoundingClientRect();
          return { name: (el.textContent ?? "").trim().slice(0, 40), left: r.left, right: r.right, top: r.top, bottom: r.bottom };
        }),
    );
    // The skip link, 6 section links, 12 tickets, the figures button, 6 source links, 11 method links, 2 trail links and the rules audit.
    expect(targets).toHaveLength(41);
    const small = targets.filter((t) => t.bottom - t.top < 43.9 || t.right - t.left < 43.9).map((t) => t.name);
    expect(small).toEqual([]);
    const apart = (a: (typeof targets)[0], b: (typeof targets)[0]) =>
      a.right <= b.left + 0.5 || b.right <= a.left + 0.5 || a.bottom <= b.top + 0.5 || b.bottom <= a.top + 0.5;
    const overlaps = targets.flatMap((a, i) => targets.slice(i + 1).filter((b) => !apart(a, b)).map((b) => `${a.name} / ${b.name}`));
    expect(overlaps).toEqual([]);
  });
}
