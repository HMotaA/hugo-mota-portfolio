import { expect, type Locator, type Page, test } from "@playwright/test";

// Keyboard, focus and high-contrast behaviour of the built site (M9).

const DATA = /\/(data|geo)\/.+\.json$/;

/** The element's distance from the top of the screen, in px. */
async function top(target: Locator): Promise<number> {
  return target.evaluate((el) => el.getBoundingClientRect().top);
}

/** Waits until every section shows its data. */
async function loaded(page: Page): Promise<void> {
  await expect(page.locator("table.board tbody tr")).toHaveCount(22);
  await expect(page.locator("svg.map-stage")).toBeVisible();
  await expect(page.locator(".manifest tbody tr")).toHaveCount(10);
  await expect(page.locator(".desk-ticket")).toHaveCount(12);
  await expect(page.locator("article.finding")).toHaveCount(6);
}

test("the skip link passes the section links: the next Tab stop is inside the content", async ({ page }) => {
  await page.goto("/");
  await loaded(page);
  await page.keyboard.press("Tab");
  await page.keyboard.press("Enter");
  // The jump is asynchronous: on a busy machine an immediate Tab could come before it.
  await expect(page).toHaveURL(/#content$/);
  await page.keyboard.press("Tab");
  const where = await page.evaluate(() => ({
    inMain: document.activeElement?.closest("main") !== null,
    inNav: document.activeElement?.closest("nav") !== null,
  }));
  expect(where).toEqual({ inMain: true, inNav: false });
});

for (const [w, h] of [
  [1280, 800],
  [375, 812],
] as const) {
  test(`at ${w} px opening a ticket keeps its button where it was pressed`, async ({ page }) => {
    await page.setViewportSize({ width: w, height: h });
    await page.goto("/");
    await loaded(page);
    const button = (n: number) => page.locator(".desk-ticket > button").nth(n - 1);
    for (const [first, second] of [
      [2, 3],
      [8, 9],
      [9, 8],
    ] as const) {
      await button(first).click();
      await expect(button(first)).toHaveAttribute("aria-expanded", "true");
      await button(second).evaluate((el) => window.scrollBy(0, el.getBoundingClientRect().top - 200));
      const before = await top(button(second));
      await button(second).click();
      await expect(button(second)).toHaveAttribute("aria-expanded", "true");
      await expect(page.locator(".desk-answer")).toHaveCount(1);
      // Two frames, so a late scroll adjustment by the browser would show.
      await page.evaluate(() => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r))));
      expect(Math.abs((await top(button(second))) - before), `ticket ${first} then ${second}`).toBeLessThanOrEqual(1);
      await button(second).click();
      await expect(page.locator(".desk-answer")).toHaveCount(0);
    }
  });

  for (const id of ["map", "manifest", "desk", "findings", "limits"]) {
    test(`a cold load of /#${id} at ${w} px lands on that section`, async ({ page }) => {
      await page.setViewportSize({ width: w, height: h });
      // The board, above every other section, answers last.
      await page.route(/tablero\.json$/, async (route) => {
        await new Promise((r) => setTimeout(r, 400));
        await route.continue();
      });
      await page.goto(`/#${id}`);
      await loaded(page);
      const section = page.locator(`#${id}`);
      // A section near the end can only come up as far as the page scrolls.
      const gap = () =>
        section.evaluate((el) => {
          const end = document.documentElement.scrollHeight - window.innerHeight - window.scrollY;
          // Where the section links stay on the screen, a section lands just under them.
          const bar = parseFloat(getComputedStyle(document.documentElement).scrollPaddingTop) || 0;
          return end <= 1 ? 0 : Math.abs(Math.round(el.getBoundingClientRect().top - bar));
        });
      await expect.poll(gap).toBeLessThanOrEqual(1);
      await expect(section).toBeInViewport();
      // The keyboard goes on from there: the first Tab stop is in the section or after it, never back at the top.
      expect(await page.evaluate(() => document.activeElement?.matches(":focus-visible") ?? false)).toBe(false);
      await page.keyboard.press("Tab");
      const onward = await section.evaluate((el) => {
        const at = document.activeElement;
        if (at === null || at === document.body) return false;
        return el.contains(at) || (el.compareDocumentPosition(at) & Node.DOCUMENT_POSITION_FOLLOWING) !== 0;
      });
      expect(onward).toBe(true);
    });
  }
}

// The page used to show its top and then jump: a layout shift of up to 0.97. What is left, under 0.07, is a line at a
// section's edge making room for data. 0.1 is the limit for a good page (web.dev/cls).
for (const [w, h] of [[375, 812], [768, 1024], [1280, 800]] as const) {
  for (const late of ["nothing", "tablero", "mesa"]) {
    test(`an address with a section opens on it at ${w} px, with no jump, ${late} late`, async ({ page }) => {
      await page.setViewportSize({ width: w, height: h });
      await page.route(new RegExp(`${late}\\.json$`), async (route) => {
        await new Promise((r) => setTimeout(r, 400));
        await route.continue();
      });
      await page.addInitScript(() => {
        const seen = window as unknown as { shift: number; away: number[] };
        seen.shift = 0;
        seen.away = [];
        new PerformanceObserver((list) => {
          for (const e of list.getEntries()) seen.shift += (e as unknown as { value: number }).value;
        }).observe({ type: "layout-shift", buffered: true });
        const look = () => {
          const desk = document.getElementById("desk");
          const bar = parseFloat(getComputedStyle(document.documentElement).scrollPaddingTop) || 0;
          if (desk) seen.away.push(Math.abs(Math.round(desk.getBoundingClientRect().top - bar)));
          requestAnimationFrame(look);
        };
        requestAnimationFrame(look);
      });
      await page.goto("/#desk");
      await loaded(page);
      await page.evaluate(() => document.fonts.ready);
      await page.waitForTimeout(300);
      // A slow machine draws few frames: the place is judged once there are enough of them.
      await page.waitForFunction(() => (window as unknown as { away: number[] }).away.length > 5);
      const seen = await page.evaluate(() => {
        const { shift, away } = window as unknown as { shift: number; away: number[] };
        return { shift, away: Math.max(...away) };
      });
      expect(seen.away).toBeLessThanOrEqual(1);
      expect(seen.shift).toBeLessThan(0.1);
      // What was kept out of sight while the page opened is back.
      await expect(page.locator("[data-opening]")).toHaveCount(0);
      await expect(page.locator("#findings")).toBeVisible();
      await expect(page.locator("footer")).toBeVisible();
    });
  }
}

test("a cold load with a hash leaves a reader who has already scrolled where they are", async ({ page }) => {
  let release: () => void = () => undefined;
  const held = new Promise<void>((r) => (release = r));
  await page.route(/tablero\.json$/, async (route) => {
    await held;
    await route.continue();
  });
  await page.goto("/#desk");
  await expect(page.locator(".desk-ticket")).toHaveCount(12);
  await page.mouse.move(200, 200);
  await page.mouse.wheel(0, 120);
  // The page opens on the section, so what must hold is what the reader has before their eyes, not the page's offset.
  const top = () => page.locator("#desk").evaluate((el) => Math.round(el.getBoundingClientRect().top));
  await expect.poll(top).toBeLessThan(-20);
  await page.waitForTimeout(300);
  const left = await top();
  release();
  await loaded(page);
  await page.waitForTimeout(300);
  expect(Math.abs((await top()) - left)).toBeLessThanOrEqual(1);
});

for (const [id, heading] of [
  ["board", "Departures"],
  ["map", "Where and when"],
  ["manifest", "Who left"],
  ["desk", "Ask the study"],
  ["findings", "What the study found, and how sure"],
] as const) {
  test(`Retry in #${id} moves focus to the heading and says when the section has loaded`, async ({ page }) => {
    let fail = true;
    await page.route(DATA, (route) => (fail ? route.fulfill({ status: 500, body: "" }) : route.continue()));
    await page.goto("/");
    const section = page.locator(`#${id}`);
    const status = section.getByRole("status");
    await expect(section.getByRole("alert")).toBeVisible();
    await expect(status).toHaveCount(1);
    await expect(status).toHaveText("");
    fail = false;
    await section.getByRole("button", { name: "Retry" }).focus();
    await page.keyboard.press("Enter");
    await expect(section.getByRole("heading", { level: 2, name: heading })).toBeFocused();
    await expect(status).toHaveText(/ loaded$/);
  });
}

test("in forced colours the band swatches keep their colours", async ({ page }) => {
  const colours = () =>
    page
      .locator(".map-legend-bands .map-legend-swatch")
      .evaluateAll((els) => els.map((el) => getComputedStyle(el).backgroundColor));
  await page.goto("/");
  await loaded(page);
  const normal = await colours();
  expect(new Set(normal).size).toBe(5);
  await page.emulateMedia({ forcedColors: "active" });
  expect(await colours()).toEqual(normal);
});

for (const colorScheme of ["light", "dark"] as const) {
  test(`in forced colours (${colorScheme}) the year labels and lines take the text colour`, async ({ page }) => {
    await page.emulateMedia({ forcedColors: "active", colorScheme });
    await page.goto("/");
    await loaded(page);
    await page.locator('.map-steps > li[data-step="2"]').evaluate((li) => li.scrollIntoView({ block: "center" }));
    await expect(page.locator(".map-rail-label")).toHaveCount(12);
    const c = await page.evaluate(() => {
      const probe = document.body.appendChild(document.createElement("span"));
      probe.style.color = "CanvasText";
      const text = getComputedStyle(probe).color;
      probe.remove();
      const of = (selector: string, key: "fill" | "stroke") => [
        ...new Set([...document.querySelectorAll(selector)].map((el) => getComputedStyle(el)[key])),
      ];
      // Lines share one colour, so each must end at its own year's height.
      const ends = new Set([...document.querySelectorAll(".map-flight")].map((el) => el.getAttribute("d")?.split(/[ ,]/).at(-1)));
      return { text, labels: of(".map-rail-label", "fill"), lines: of(".map-flight", "stroke"), ends: ends.size };
    });
    expect(c).toEqual({ text: c.text, labels: [c.text], lines: [c.text], ends: 12 });
  });
}

test("a table is a Tab stop only while it scrolls, also after a resize", async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 800 });
  await page.goto("/");
  await loaded(page);
  await page.getByRole("button", { name: "Show the figures as a table" }).click();
  const boxes = () =>
    page.locator(".table-scroll").evaluateAll((els) => ({
      wrong: els.filter((el) => el.scrollWidth > el.clientWidth !== (el.getAttribute("tabindex") === "0")).length,
      stops: els.filter((el) => el.getAttribute("tabindex") === "0").length,
    }));
  await expect.poll(boxes).toEqual({ wrong: 0, stops: 0 });
  await page.setViewportSize({ width: 375, height: 800 });
  await expect.poll(boxes).toEqual({ wrong: 0, stops: 1 });
  await page.setViewportSize({ width: 1280, height: 800 });
  await expect.poll(boxes).toEqual({ wrong: 0, stops: 0 });
});

test("the year table's Department heading stays over the department names while the years scroll", async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 800 });
  await page.goto("/");
  await loaded(page);
  await page.getByRole("button", { name: "Show the figures as a table" }).click();
  const box = page.getByRole("region", { name: /^The lines on the map/ });
  const at = await box.evaluate((el) => {
    el.scrollLeft = 320;
    const left = (s: string) => Math.round((el.querySelector(s) as HTMLElement).getBoundingClientRect().left);
    return { scrolled: el.scrollLeft, head: left("thead th"), name: left("tbody th"), box: Math.round(el.getBoundingClientRect().left) };
  });
  expect(at).toEqual({ scrolled: 320, head: at.box, name: at.box, box: at.box });
});
