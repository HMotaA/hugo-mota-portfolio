import AxeBuilder from "@axe-core/playwright";
import { expect, type Page, test } from "@playwright/test";

/** Waits until no CSS animation is running (the board's rows flip once on load; axe reads them after). */
async function settled(page: Page): Promise<void> {
  await page.waitForFunction(() => document.getAnimations().every((a) => a.playState !== "running"));
}

/** The marked step and the step with the largest share of its height in view, once scrolling has settled. */
async function markedAndMostVisible(page: Page): Promise<[string, string]> {
  await page.waitForTimeout(500);
  return page.evaluate(() => {
    const steps = [...document.querySelectorAll<HTMLElement>(".map-steps > li")].map((li) => {
      const r = li.getBoundingClientRect();
      const share = Math.max(0, Math.min(r.bottom, window.innerHeight) - Math.max(r.top, 0)) / r.height;
      return { n: li.dataset.step ?? "", share, marked: li.getAttribute("aria-current") === "step" };
    });
    const top = steps.reduce((a, b) => (b.share > a.share ? b : a));
    return [steps.find((s) => s.marked)?.n ?? "none", top.n];
  });
}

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
      const [marked, mostVisible] = await markedAndMostVisible(page);
      expect(marked).toBe(mostVisible);
      await page.locator('.map-steps > li[data-step="2"]').evaluate((li) => li.scrollIntoView({ block: "center" }));
      expect(await markedAndMostVisible(page)).toEqual(["2", "2"]);
      await expect(page.locator(".map-flights")).toHaveCount(1);
      await expect(stage).toBeInViewport();
      const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
      expect(overflow).toBeLessThanOrEqual(0);
      await settled(page);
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
  await expect(page.locator("#map").getByRole("table")).toHaveCount(5);
  await expect(page.locator("#map-table").getByRole("rowheader", { name: "Huehuetenango" }).first()).toBeVisible();
});

for (const [w, h] of [
  [1440, 900],
  [375, 812],
] as const) {
  test(`the gap map step at ${w} px: municipalities, hatch, legend, no overflow, axe`, async ({ page }) => {
    await page.setViewportSize({ width: w, height: h });
    await page.goto("/");
    await page.locator('.map-steps > li[data-step="5"] p').first().scrollIntoViewIfNeeded();
    await page.mouse.wheel(0, h / 3);
    await expect(page.locator('.map-steps > li[aria-current="step"]')).toHaveAttribute("data-step", "5");
    await expect(page.locator("path.map-municipality")).toHaveCount(331);
    await expect(page.locator('path.map-municipality[data-clase="hidden"]')).toHaveCount(17);
    await expect(page.locator(".map-legend-gap > li")).toHaveCount(4);
    await expect(page.locator("svg.map-stage")).toBeInViewport();
    const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
    expect(overflow).toBeLessThanOrEqual(0);
    await settled(page);
    const result = await new AxeBuilder({ page }).analyze();
    expect(result.violations).toEqual([]);
  });
}

test("the gap legend lays out like the band legend, with no list markers", async ({ page }) => {
  await page.goto("/");
  await page.locator('.map-steps > li[data-step="5"] p').first().scrollIntoViewIfNeeded();
  await page.mouse.wheel(0, 300);
  const style = await page
    .locator(".map-legend-gap")
    .evaluate((el) => [getComputedStyle(el).listStyleType, getComputedStyle(el).display]);
  expect(style).toEqual(["none", "flex"]);
});

// Phones: the map and its legend stay on top; each step's text is read in the space below them (B-093).
for (const [w, h] of [
  [375, 812],
  [375, 667],
] as const) {
  test(`at ${w}x${h} no step text covers the legend, and each step's text is readable`, async ({ page }) => {
    await page.setViewportSize({ width: w, height: h });
    await page.goto("/");
    for (const n of [1, 2, 3, 4, 5]) {
      const p = page.locator(`.map-steps > li[data-step="${n}"] p`).first();
      await p.evaluate((el) => el.scrollIntoView({ block: "end" }));
      // The key has another height at each step: until the page has changed step, it can stand over the words.
      await expect(page.locator(`.map-steps > li[data-step="${n}"]`)).toHaveAttribute("aria-current", "step");
      const hits = await page.evaluate((step) => {
        const at = (el: Element | null) => {
          const r = el?.getBoundingClientRect();
          if (!r) return "missing";
          const x = r.left + Math.min(r.width / 2, 40);
          const ok = [r.top + 2, r.top + r.height / 2, r.bottom - 2].every((y) => {
            const hit = document.elementFromPoint(x, y);
            return hit !== null && el?.contains(hit) === true;
          });
          return ok ? "visible" : "covered";
        };
        return {
          legend: at(document.querySelector(".map-legend-title")),
          heading: at(document.querySelector(`.map-steps > li[data-step="${step}"] h3`)),
          text: at(document.querySelector(`.map-steps > li[data-step="${step}"] p`)),
        };
      }, n);
      expect(hits, `step ${n}`).toEqual({ legend: "visible", heading: "visible", text: "visible" });
    }
  });
}

test("at 375x812 the longest step fits whole under the pinned map", async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 812 });
  await page.goto("/");
  await expect(page.locator('main > [data-load="ready"]')).toHaveCount(5);
  await page.evaluate(() => document.fonts.ready);
  const step = page.locator('.map-steps > li[data-step="5"]');
  await step.evaluate((el) => el.scrollIntoView({ block: "end", behavior: "instant" }));
  await expect(step).toHaveAttribute("aria-current", "step");
  const room = () => step.evaluate((el) => {
    const pin = document.querySelector(".map-pin") as HTMLElement;
    return Math.round(el.children[0].getBoundingClientRect().top - pin.getBoundingClientRect().bottom);
  });
  await expect.poll(room).toBeGreaterThanOrEqual(0);
});

// A reader of the last step missed that the map says nothing about any one person: the sentence stood under the whole
// section, a screen or more away (2027-01-01). Every size at which the map stays on the screen.
const SAYS = "These are municipal patterns, not facts about any person or household.";
for (const [w, h] of [
  [320, 568],
  [360, 740],
  [375, 667],
  [375, 812],
  [667, 375],
  [768, 1024],
  [844, 390],
  [1024, 600],
  [1280, 800],
] as const) {
  test(`at ${w}x${h} every step shows, once, what the map does not say`, async ({ page }) => {
    await page.setViewportSize({ width: w, height: h });
    await page.goto("/");
    await expect(page.locator('main > [data-load="ready"]')).toHaveCount(5);
    await page.evaluate(() => document.fonts.ready);
    for (const n of [1, 2, 3, 4, 5]) {
      const step = page.locator(`.map-steps > li[data-step="${n}"]`);
      // A step is read at the foot of a narrow screen, and in the middle of a wide one.
      await step.evaluate((el) => el.scrollIntoView({ block: window.innerWidth <= 820 ? "end" : "center", behavior: "instant" }));
      await expect(step).toHaveAttribute("aria-current", "step");
      const seen = () =>
        page.locator("#map p").filter({ hasText: SAYS }).evaluateAll((all) =>
          all.map((el) => {
            const words = document.createRange();
            words.selectNodeContents(el);
            const lines = [...words.getClientRects()];
            return lines.every((r) => [r.left + 2, r.right - 2].every((x) => el.contains(document.elementFromPoint(x, (r.top + r.bottom) / 2))));
          }),
        );
      await expect.poll(seen, { message: `step ${n}` }).toEqual([true]);
    }
  });
}
