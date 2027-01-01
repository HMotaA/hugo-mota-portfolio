import { expect, type Page, test } from "@playwright/test";

// Safari has no scroll anchoring (browser check, 2026-12-31). On a phone the map's taller key pushed the steps down,
// which brought back the step before, which pulled them up again: the page shook without end. And data that came late
// above the reader moved the page by thousands of pixels. Chromium plays Safari here, with its anchoring off.
async function likeSafari(page: Page): Promise<void> {
  await page.addInitScript(() => {
    const supports = CSS.supports.bind(CSS);
    CSS.supports = (...words: string[]) => !words.join(" ").includes("overflow-anchor") && (supports as (...w: string[]) => boolean)(...words);
    document.addEventListener("readystatechange", () => document.documentElement.style.setProperty("overflow-anchor", "none"));
  });
}

/** Goes down the map 40 px at a time: how often a step still changes at rest, how far the words move, the steps seen. */
const walk = (page: Page) =>
  page.evaluate(async () => {
    const list = document.querySelector(".map-steps") as HTMLElement;
    const third = list.children[2] as HTMLElement;
    const frames = async (n: number) => {
      for (let i = 0; i < n; i++) await new Promise((r) => requestAnimationFrame(r));
    };
    let changes = 0;
    new MutationObserver((all) => (changes += all.length)).observe(list, { subtree: true, attributeFilter: ["aria-current"] });
    const from = window.scrollY + list.getBoundingClientRect().top - window.innerHeight;
    const steps = new Set<string | undefined>();
    let moved = 0;
    let restless = 0;
    for (let y = from; y < from + list.offsetHeight + window.innerHeight; y += 40) {
      window.scrollTo({ top: y, behavior: "instant" });
      const at = third.getBoundingClientRect().top;
      await frames(3);
      changes = 0;
      await frames(3);
      if (changes > 0) restless += 1;
      moved = Math.max(moved, Math.abs(third.getBoundingClientRect().top - at));
      steps.add(document.querySelector<HTMLElement>('.map-steps [aria-current="step"]')?.dataset.step);
    }
    return { restless, moved: Math.round(moved), steps: steps.size };
  });

for (const [w, h] of [[375, 667], [375, 812], [768, 1024], [667, 375], [1280, 800]] as const) {
  test(`at ${w}x${h} the map's steps stand still wherever the reader stops`, async ({ page }) => {
    await page.setViewportSize({ width: w, height: h });
    await likeSafari(page);
    await page.goto("/");
    await expect(page.locator('main > [data-load="ready"]')).toHaveCount(5);
    await page.evaluate(() => document.fonts.ready);
    expect(await walk(page)).toEqual({ restless: 0, moved: 0, steps: 5 });
  });
}

for (const address of ["/", "/#desk"]) {
  test(`data that comes late above the reader does not move what they read, opened at ${address}`, async ({ page }) => {
    await page.setViewportSize({ width: 375, height: 812 });
    await likeSafari(page);
    let release: () => void = () => undefined;
    const held = new Promise<void>((r) => (release = r));
    await page.route(/(tablero|manifiesto)\.json$/, async (route) => {
      await held;
      await route.continue();
    });
    await page.goto(address);
    await expect(page.locator(".desk-ticket")).toHaveCount(12);
    const top = () => page.locator(".desk-ticket").nth(3).evaluate((el) => Math.round(el.getBoundingClientRect().top));
    await page.mouse.move(200, 200);
    await page.mouse.wheel(0, 100);
    await page.waitForTimeout(200);
    await page.locator(".desk-ticket").nth(3).evaluate((el) => window.scrollBy({ top: el.getBoundingClientRect().top - 300, behavior: "instant" }));
    await page.waitForTimeout(200);
    const before = await top();
    release();
    await expect(page.locator('main > [data-load="ready"]')).toHaveCount(5);
    await page.waitForTimeout(300);
    expect(Math.abs((await top()) - before)).toBeLessThanOrEqual(1);
  });
}

// The gate's run of 2026-12-31 failed now and then, by 26 px and by 310. The two causes, each made to happen every time:
// the key wraps to another line once its font is there, and a link followed in the frame in which the board arrives.
test("a font that comes after the map leaves its steps standing still", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await likeSafari(page);
  let release: () => void = () => undefined;
  const held = new Promise<void>((r) => (release = r));
  await page.route(/\.woff2$/, async (route) => {
    await held;
    await route.continue();
  });
  await page.goto("/", { waitUntil: "commit" });
  await expect(page.locator('main > [data-load="ready"]')).toHaveCount(5);
  const height = () => page.locator(".map-pin").evaluate((el) => el.getBoundingClientRect().height);
  const before = await height();
  release();
  await expect.poll(height).not.toBe(before);
  await page.evaluate(() => document.fonts.ready);
  await page.waitForTimeout(100);
  expect(await walk(page)).toEqual({ restless: 0, moved: 0, steps: 5 });
});

test("a section gone to as the board arrives stays where it was put", async ({ page }) => {
  await page.setViewportSize({ width: 768, height: 1024 });
  await likeSafari(page);
  let release: () => void = () => undefined;
  const held = new Promise<void>((r) => (release = r));
  await page.route(/tablero\.json$/, async (route) => {
    await held;
    await route.continue();
  });
  await page.goto("/");
  await expect(page.locator(".desk-ticket")).toHaveCount(12);
  await page.waitForTimeout(200);
  const gone = page.evaluate(async () => {
    const board = document.querySelector("main > [data-load]") as HTMLElement;
    const desk = document.querySelector("#desk") as HTMLElement;
    await new Promise<void>((done) => {
      const seen = new MutationObserver(() => {
        if (document.querySelectorAll('main > [data-load="ready"]').length < 5) return;
        seen.disconnect();
        done();
      });
      seen.observe(board.parentElement as HTMLElement, { subtree: true, attributeFilter: ["data-load"], childList: true });
    });
    desk.scrollIntoView({ behavior: "instant", block: "start" });
    const at = desk.getBoundingClientRect().top;
    for (let i = 0; i < 6; i++) await new Promise((r) => requestAnimationFrame(r));
    return Math.round(Math.abs(desk.getBoundingClientRect().top - at));
  });
  release();
  expect(await gone).toBe(0);
});

test("a phone turned in the middle of the map, and back, leaves its steps standing still", async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 667 });
  await likeSafari(page);
  await page.goto("/");
  await expect(page.locator('main > [data-load="ready"]')).toHaveCount(5);
  await page.evaluate(() => document.fonts.ready);
  for (const [width, height] of [[667, 375], [375, 667]] as const) {
    await page.locator('.map-steps [data-step="4"] h3').evaluate((el) => window.scrollBy({ top: el.getBoundingClientRect().top - window.innerHeight * 0.8, behavior: "instant" }));
    await expect(page.locator('.map-steps [data-step="4"]')).toHaveAttribute("aria-current", "step");
    await page.setViewportSize({ width, height });
    await page.waitForTimeout(200);
    expect(await walk(page)).toEqual({ restless: 0, moved: 0, steps: 5 });
  }
});

/** Six frames: the scroll or the new size is laid out, seen by the page's observers and painted. */
const drawn = (page: Page) =>
  page.evaluate(async () => {
    for (let i = 0; i < 6; i++) await new Promise((r) => requestAnimationFrame(r));
  });

// Turned on its side the page is thousands of pixels shorter, and the reader was left past the map (2027-01-01).
for (const [w, h] of [[375, 667], [390, 844], [768, 1024]] as const) {
  for (const step of [1, 2, 4, 5]) {
    test(`a phone of ${w}x${h} turned at the map's step ${step}, and back, stays at that step`, async ({ page }) => {
      await page.setViewportSize({ width: w, height: h });
      await likeSafari(page);
      await page.goto("/");
      await expect(page.locator('main > [data-load="ready"]')).toHaveCount(5);
      await page.evaluate(() => document.fonts.ready);
      const item = page.locator(`.map-steps [data-step="${step}"]`);
      await item.evaluate((el) => window.scrollBy({ top: el.getBoundingClientRect().bottom - window.innerHeight, behavior: "instant" }));
      // Step 1 is marked before anyone scrolls: the phone is turned once the page with the step in view has been drawn.
      await drawn(page);
      await expect(item).toHaveAttribute("aria-current", "step");
      for (const [width, height] of [[h, w], [w, h]] as const) {
        await page.setViewportSize({ width, height });
        await drawn(page);
        await expect(item).toHaveAttribute("aria-current", "step");
        // Its words are on the screen, or begin there where they are taller than it.
        const words = await item.evaluate((el) => {
          const top = el.children[0].getBoundingClientRect().top;
          const bottom = el.children[el.children.length - 1].getBoundingClientRect().bottom;
          return { begin: top >= 0 && top < window.innerHeight, end: bottom <= window.innerHeight || bottom - top > window.innerHeight };
        });
        expect(words, `${width}x${height}`).toEqual({ begin: true, end: true });
      }
    });
  }
}

test("a phone turned while the reader is past the map does not bring them back to it", async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 667 });
  await likeSafari(page);
  await page.goto("/");
  await expect(page.locator('main > [data-load="ready"]')).toHaveCount(5);
  await page.evaluate(() => document.fonts.ready);
  await page.locator("#desk").evaluate((el) => window.scrollBy({ top: el.getBoundingClientRect().top - 100, behavior: "instant" }));
  await page.waitForTimeout(200);
  for (const [width, height] of [[667, 375], [375, 667]] as const) {
    await page.setViewportSize({ width, height });
    await page.waitForTimeout(200);
    expect(await page.locator(".map-steps").evaluate((el) => el.getBoundingClientRect().bottom)).toBeLessThan(0);
  }
});

test("with text at 200% the map's steps stand still", async ({ page }) => {
  await page.setViewportSize({ width: 768, height: 1024 });
  await likeSafari(page);
  await page.goto("/");
  await expect(page.locator('main > [data-load="ready"]')).toHaveCount(5);
  await page.evaluate(() => document.fonts.ready);
  await page.evaluate(() => document.documentElement.style.setProperty("font-size", "200%"));
  await page.waitForTimeout(200);
  expect(await walk(page)).toEqual({ restless: 0, moved: 0, steps: 5 });
});

test("a reload at the map's fourth step comes back to it, and the steps stand still", async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 812 });
  await likeSafari(page);
  await page.goto("/");
  await expect(page.locator('main > [data-load="ready"]')).toHaveCount(5);
  const heading = page.locator('.map-steps [data-step="4"] h3');
  await heading.evaluate((el) => window.scrollBy({ top: el.getBoundingClientRect().top - window.innerHeight * 0.8, behavior: "instant" }));
  await page.waitForTimeout(400);
  const top = () => heading.evaluate((el) => Math.round(el.getBoundingClientRect().top));
  const before = await top();
  await page.reload();
  await expect(page.locator('main > [data-load="ready"]')).toHaveCount(5);
  await page.waitForTimeout(400);
  expect(Math.abs((await top()) - before)).toBeLessThanOrEqual(1);
  expect(await walk(page)).toEqual({ restless: 0, moved: 0, steps: 5 });
});
