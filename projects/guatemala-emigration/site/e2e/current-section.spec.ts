import { expect, type Page, test } from "@playwright/test";

// The section links mark the section being read (M10), also when the page opens at a section's address.

const TITLES = { board: "Departures", map: "Where and when", manifest: "Who left", desk: "Ask the study", findings: "What else", limits: "Limits and method" };

const marked = (page: Page) => page.locator('.section-nav a[aria-current="location"]');

async function loaded(page: Page): Promise<void> {
  await expect(page.locator("table.board tbody tr")).toHaveCount(22);
  await expect(page.locator("svg.map-stage")).toBeVisible();
  await expect(page.locator(".manifest tbody tr")).toHaveCount(10);
  await expect(page.locator(".desk-ticket")).toHaveCount(12);
  await expect(page.locator("article.finding")).toHaveCount(6);
  await page.evaluate(() => document.fonts.ready);
}

for (const [w, h] of [
  [375, 812],
  [768, 1024],
  [1280, 800],
  [1440, 900],
] as const) {
  test.describe(`at ${w} px`, () => {
    test.use({ viewport: { width: w, height: h } });

    for (const [id, title] of Object.entries(TITLES)) {
      test(`a cold load of /#${id} marks its link, before and after the data arrives`, async ({ page }) => {
        let release: () => void = () => undefined;
        const held = new Promise<void>((r) => (release = r));
        await page.route(/\/(data|geo)\/.+\.json$/, async (route) => {
          await held;
          await route.continue();
        });
        await page.goto(`/#${id}`);
        await expect(marked(page)).toHaveText([title]);
        release();
        await loaded(page);
        await page.waitForTimeout(300);
        await expect(marked(page)).toHaveText([title]);
      });
    }

    test("the mark follows the reader down and up the page, and each link's click", async ({ page }) => {
      await page.goto("/");
      await loaded(page);
      await expect(marked(page)).toHaveText(["Departures"]);
      const ids = Object.keys(TITLES) as (keyof typeof TITLES)[];
      for (const id of [...ids, ...ids.toReversed()]) {
        await page.locator(`#${id}`).evaluate((el) => window.scrollBy({ top: el.getBoundingClientRect().top - 100, behavior: "instant" }));
        await expect(marked(page)).toHaveText([TITLES[id]]);
      }
      for (const id of ids) {
        await page.locator(`.section-nav a[href="#${id}"]`).click();
        await expect(marked(page)).toHaveText([TITLES[id]]);
      }
    });
  });
}

for (const [w, h] of [
  [821, 720],
  [1280, 720],
  [1440, 900],
] as const) {
  test(`at ${w}x${h} the links stay in sight and cover no heading, no map and no focused control`, async ({ page }) => {
    await page.setViewportSize({ width: w, height: h });
    await page.goto("/#manifest");
    await loaded(page);
    const bar = page.locator(".section-nav");
    const bottom = () => bar.evaluate((el) => el.getBoundingClientRect().bottom);
    await expect.poll(() => bar.evaluate((el) => el.getBoundingClientRect().top)).toBe(0);
    await expect(page.getByRole("heading", { level: 2, name: "Who left" })).toBeInViewport({ ratio: 1 });
    expect(await page.locator("#manifest h2").evaluate((el) => el.getBoundingClientRect().top)).toBeGreaterThanOrEqual(await bottom());

    await page.locator('.map-steps > li[data-step="3"]').evaluate((li) => li.scrollIntoView({ block: "center" }));
    await expect(page.locator('.map-steps > li[aria-current="step"]')).toHaveAttribute("data-step", "3");
    expect(await page.locator(".map-pin").evaluate((el) => el.getBoundingClientRect().top)).toBeGreaterThanOrEqual((await bottom()) - 0.5);
    await expect(page.locator(".map-legend-lines")).toBeInViewport({ ratio: 1 });

    // Backwards from the end, so each control comes in from above, under the links.
    await page.locator("footer a").last().focus();
    for (let i = 0; i < 40; i++) {
      await page.keyboard.press("Shift+Tab");
      const at = await page.evaluate(() => {
        const el = document.activeElement as HTMLElement;
        const inBar = el.closest(".section-nav, header") !== null || el.classList.contains("skip-link");
        const bar = document.querySelector(".section-nav") as HTMLElement;
        return { inBar, name: el.textContent?.trim().slice(0, 40), under: bar.getBoundingClientRect().bottom - el.getBoundingClientRect().top, tall: el.offsetHeight > window.innerHeight - 100 };
      });
      if (at.inBar) break;
      if (!at.tall) expect(at.under, at.name).toBeLessThanOrEqual(0.5);
    }
  });
}

test("on a phone the links scroll away, so the pinned map keeps the screen", async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 667 });
  await page.goto("/");
  expect(await page.locator(".section-nav").evaluate((el) => getComputedStyle(el).position)).toBe("static");
});

test("in forced colours the mark still shows, by its heavier underline", async ({ page }) => {
  await page.emulateMedia({ forcedColors: "active" });
  await page.goto("/#desk");
  const line = (selector: string) => page.locator(selector).evaluate((el) => getComputedStyle(el).textDecorationThickness);
  expect(await line('.section-nav a[href="#desk"]')).toBe("2px");
  expect(await line('.section-nav a[href="#map"]')).not.toBe("2px");
});
