import { expect, type Page, test } from "@playwright/test";

// Layout defects found by eye in the UI pass of 2026-12-26 (M9), each measured on the built site.

/** Opens the page at a size and brings a map step to the middle of the screen. */
async function atStep(page: Page, width: number, height: number, step: number): Promise<void> {
  await page.setViewportSize({ width, height });
  await page.goto("/");
  await expect(page.locator("svg.map-stage")).toBeVisible();
  await page.evaluate(() => document.fonts.ready);
  await page.locator(`.map-steps > li[data-step="${step}"]`).evaluate((li) => li.scrollIntoView({ block: "center" }));
  await expect(page.locator('.map-steps > li[aria-current="step"]')).toHaveAttribute("data-step", String(step));
}

for (const [w, h] of [
  [360, 740],
  [390, 844],
  [768, 1024],
] as const) {
  test(`at ${w}x${h} the first year on the pinned map's rail is not cut by the top of the screen`, async ({ page }) => {
    await atStep(page, w, h, 2);
    const label = page.locator("text.map-rail-label").first();
    await expect(label).toHaveText("2008");
    const seen = await label.evaluate((el) => ({
      top: el.getBoundingClientRect().top,
      overflow: getComputedStyle(el.closest("svg") as SVGSVGElement).overflowY,
    }));
    expect(seen.top).toBeGreaterThanOrEqual(0);
    expect(seen.overflow).toBe("visible");
  });
}

for (const [w, h] of [
  [1280, 600],
  [1024, 600],
] as const) {
  test(`on a short laptop window, ${w}x${h}, the pinned map leaves room for its whole legend`, async ({ page }) => {
    await atStep(page, w, h, 2);
    await expect(page.locator(".map-legend-lines")).toBeInViewport({ ratio: 1 });
    expect(await page.locator(".map-pin").evaluate((el) => el.getBoundingClientRect().top)).toBeLessThanOrEqual(1);
  });
}

for (const w of [390, 1280]) {
  test(`at ${w} px the figures tables read from the left, headings over their numbers`, async ({ page }) => {
    await page.setViewportSize({ width: w, height: 800 });
    await page.goto("/");
    await page.getByRole("button", { name: "Show the figures as a table" }).click();
    await expect(page.locator("#map-table table")).toHaveCount(5);
    const tables = await page.locator("#map-table table").evaluateAll((all) =>
      all.map((t) => {
        const align = (s: string) => getComputedStyle(t.querySelector(s) as HTMLElement).textAlign;
        const caption = t.querySelector(".scroll-caption") as HTMLElement;
        return {
          caption: align("caption"),
          same: align("thead th:last-child") === align("tbody td:last-child"),
          lines: Math.round(caption.getBoundingClientRect().height / parseFloat(getComputedStyle(caption).lineHeight)),
        };
      }),
    );
    for (const t of tables) {
      expect(t).toMatchObject({ caption: "start", same: true });
      expect(t.lines).toBeLessThanOrEqual(4);
    }
  });
}

for (const [w, most] of [
  [360, 3],
  [390, 2],
] as const) {
  test(`at ${w} px the manifest's headings take at most ${most} lines and its labels two`, async ({ page }) => {
    await page.setViewportSize({ width: w, height: 800 });
    await page.goto("/");
    await expect(page.locator(".manifest tbody tr")).toHaveCount(10);
    await page.evaluate(() => document.fonts.ready);
    const lines = (selector: string) =>
      page.locator(selector).evaluateAll((cells) =>
        Math.max(
          ...cells.map((c) => {
            const text = document.createRange();
            text.selectNodeContents(c);
            return new Set([...text.getClientRects()].map((r) => Math.round(r.top))).size;
          }),
        ),
      );
    expect(await lines(".manifest thead th")).toBeLessThanOrEqual(most);
    expect(await lines(".manifest tbody th")).toBeLessThanOrEqual(2);
  });
}

test("the board's status stands clear of the count beside it", async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 800 });
  await page.goto("/");
  const row = page.locator("table.board tbody tr").first();
  const gap = await row.evaluate((tr) => {
    const edge = (cell: Element, side: "left" | "right") => {
      const text = document.createRange();
      text.selectNodeContents(cell);
      return text.getBoundingClientRect()[side];
    };
    return edge(tr.children[3] as Element, "left") - edge(tr.children[2] as Element, "right");
  });
  expect(gap).toBeGreaterThanOrEqual(32);
});

test("the section links follow the title with one gap, not two", async ({ page }) => {
  await page.goto("/");
  const gap = await page.evaluate(() => {
    const at = (s: string) => (document.querySelector(s) as HTMLElement).getBoundingClientRect();
    return at(".section-nav ol").top - at("header > :last-child").bottom;
  });
  expect(gap).toBeLessThanOrEqual(48);
});

test("an open answer keeps its sources clear of its claims", async ({ page }) => {
  await page.goto("/");
  await page.locator(".desk-ticket > button").first().click();
  const gap = await page.evaluate(() => {
    const at = (s: string) => (document.querySelector(s) as HTMLElement).getBoundingClientRect();
    return at(".desk-sources").top - at(".desk-claims").bottom;
  });
  expect(gap).toBeGreaterThanOrEqual(8);
});

for (const w of [360, 390]) {
  test(`at ${w} px the findings table stacks: each value beside its heading, still a table to a screen reader`, async ({ page }) => {
    await page.setViewportSize({ width: w, height: 800 });
    await page.goto("/");
    const table = page.getByRole("table", { name: /^The four associations/ });
    await expect(table.getByRole("row")).toHaveCount(5);
    await expect(table.getByRole("columnheader")).toHaveCount(5);
    await expect(table.getByRole("rowheader")).toHaveCount(4);
    const cells = table.getByRole("cell");
    await expect(cells).toHaveCount(16);
    const seen = await cells.evaluateAll((all) =>
      all.map((c) => ({
        display: getComputedStyle(c).display,
        label: getComputedStyle(c, "::before").content.includes(c.getAttribute("data-label") ?? "?"),
        wide: c.getBoundingClientRect().width,
        inside: c.scrollWidth <= c.clientWidth,
      })),
    );
    for (const c of seen) {
      expect(c).toMatchObject({ display: "grid", label: true, inside: true });
      expect(c.wide).toBeGreaterThan(300);
    }
  });

  test(`at ${w} px a wrapped method link keeps its bullet on its first line`, async ({ page }) => {
    await page.setViewportSize({ width: w, height: 800 });
    await page.goto("/");
    const links = await page.locator(".limits-method a").evaluateAll((all) =>
      all.map((a) => ({ display: getComputedStyle(a).display, lines: a.getClientRects().length })),
    );
    expect(Math.max(...links.map((l) => l.lines))).toBeGreaterThan(1);
    for (const l of links) expect(l.display).toBe("inline");
  });
}

test("on a tall tablet the pinned map uses the height it has", async ({ page }) => {
  await atStep(page, 768, 1024, 2);
  const gap = await page.evaluate(() => {
    const at = (s: string) => (document.querySelector(s) as HTMLElement).getBoundingClientRect();
    return at('.map-steps > li[data-step="2"] h3').top - at(".map-pin").bottom;
  });
  expect(gap).toBeGreaterThanOrEqual(0);
  expect(gap).toBeLessThanOrEqual(200);
});
