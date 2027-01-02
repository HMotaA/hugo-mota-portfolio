import { expect, type Page, test } from "@playwright/test";

// On paper (browser check, 2026-12-31): a browser prints no backgrounds, so the board's pale letters stood on white at
// about 2:1, the map's key had lost its colours, and the steps of the map spread over three nearly empty pages.
for (const width of [700, 1280]) {
  test(`printed from ${width} px the board reads, the key keeps its colours and the map's steps stand together`, async ({ page }) => {
    await page.setViewportSize({ width, height: 800 });
    await page.emulateMedia({ media: "print" });
    await page.goto("/");
    await expect(page.locator('main > [data-load="ready"]')).toHaveCount(5);
    const seen = await page.evaluate(() => {
      const style = (s: string) => getComputedStyle(document.querySelector(s) as Element);
      const ink = getComputedStyle(document.body).color;
      const steps = [...document.querySelectorAll<HTMLElement>(".map-steps > li")];
      // What a step holds beyond its own words.
      const empty = steps.map((li) => li.offsetHeight - [...li.children].reduce((sum, el) => sum + (el as HTMLElement).offsetHeight, 0));
      return {
        board: [".board tbody td", ".board tbody th", ".board thead th"].map((s) => style(s).color === ink),
        key: style(".map-legend-swatch").getPropertyValue("print-color-adjust"),
        pin: [style(".map-pin").position, style(".section-nav").position],
        empty: Math.max(...empty) < 120,
        rows: style(".board tbody tr").breakInside,
      };
    });
    expect(seen).toEqual({ board: [true, true, true], key: "exact", pin: ["static", "static"], empty: true, rows: "avoid" });
  });
}

// The width that A4 and Letter leave between a browser's usual margins, and a narrower one (Safari's are wider).
for (const [paper, width] of [["A4", 717], ["Letter", 739], ["A4 with wide margins", 640]] as const) {
  test(`every table fits ${paper}, with the figures and every answer open`, async ({ page }) => {
    await page.setViewportSize({ width, height: 1000 });
    await page.goto("/");
    await expect(page.locator('main > [data-load="ready"]')).toHaveCount(5);
    await page.evaluate(() => document.fonts.ready);
    await page.getByRole("button", { name: "Show the figures as a table" }).click();
    await expect(page.locator("#map-table table")).toHaveCount(5);
    await page.emulateMedia({ media: "print" });
    const over = await page.locator(".table-scroll").evaluateAll((all) =>
      all.map((el) => {
        const edge = el.getBoundingClientRect().right;
        return Math.max(...[...el.querySelectorAll("th, td")].map((cell) => {
          const words = document.createRange();
          words.selectNodeContents(cell);
          return Math.round(words.getBoundingClientRect().right - edge);
        }));
      }),
    );
    expect(over.length).toBeGreaterThanOrEqual(8);
    expect(Math.max(...over)).toBeLessThanOrEqual(0);
  });
}

test("printed as it opens, no row is still turning into place", async ({ page }) => {
  await page.emulateMedia({ media: "print" });
  await page.goto("/");
  await expect(page.locator(".board-row")).toHaveCount(22);
  await expect(page.locator(".manifest-row")).toHaveCount(10);
  const moving = await page.locator(".board-row, .manifest-row > th").evaluateAll((all) => all.filter((el) => getComputedStyle(el).animationName !== "none").length);
  expect(moving).toBe(0);
});

// The sheets themselves (2027-01-01): a real PDF is printed, and a link put round some words tells the sheets they are on.
// Printed from a wide window on A4, the map stood on one sheet and its key and caution on the next.
type Sheets = Record<string, number[]>;
const probe = (page: Page, marks: [string, string][]) =>
  page.evaluate((all) => {
    for (const [name, selector] of all) {
      const el = document.querySelector(selector);
      if (!el) throw new Error(`nothing at ${selector}`);
      const a = document.createElement("a");
      a.href = `probe:${name}`;
      a.append(...el.childNodes);
      el.append(a);
    }
  }, marks);

/** The sheets of every probe, read from the PDF's own link notes, which Chromium writes uncompressed. */
function sheetsOf(pdf: Buffer): Sheets {
  const objects = new Map([...pdf.toString("latin1").matchAll(/(\d+) 0 obj\s([\s\S]*?)endobj/g)].map((m) => [m[1], m[2] ?? ""]));
  const pages = [...objects.values()].filter((o) => /\/Type\s*\/Page\b/.test(o));
  const sheets: Sheets = {};
  pages.forEach((o, i) => {
    const notes = /\/Annots\s*\[([^\]]*)\]/.exec(o)?.[1] ?? "";
    for (const [, ref] of notes.matchAll(/(\d+) 0 R/g)) {
      const name = /probe:([\w-]+)/.exec(objects.get(ref) ?? "")?.[1];
      if (name) sheets[name] = [...new Set([...(sheets[name] ?? []), i + 1])];
    }
  });
  return sheets;
}

const MARGIN = { top: "0.4in", bottom: "0.4in", left: "0.4in", right: "0.4in" };
for (const format of ["A4", "Letter"] as const) {
  for (const landscape of [false, true]) {
    test(`on ${format} ${landscape ? "landscape" : "portrait"} no sheet ends inside the map, a step, a table's top or the footer`, async ({ page }) => {
      await page.goto("/");
      await expect(page.locator('main > [data-load="ready"]')).toHaveCount(5);
      await page.getByRole("button", { name: "Show the figures as a table" }).click();
      await page.locator('li[data-step="4"]').evaluate((el) => el.scrollIntoView({ block: "center", behavior: "instant" }));
      await expect(page.locator('li[data-step="4"]')).toHaveAttribute("aria-current", "step");
      const ids = await page.locator(".table-scroll caption").evaluateAll((all) => all.map((el) => el.id));
      expect(ids.length).toBeGreaterThanOrEqual(8);
      // Each pair stands on one sheet: the first words of a thing, and the last that must stay with them.
      const together: [string, string, string][] = [
        ["map", "#map-heading", ".map-pin > .ecological"],
        ["footer", "footer > p:first-child", "footer nav li:last-child > a"],
        ...[1, 2, 3, 4, 5].map((n): [string, string, string] => [`step-${n}`, `li[data-step="${n}"] > h3`, `li[data-step="${n}"] > p:last-child`]),
        ...ids.map((id): [string, string, string] => [id, `#${id} > span`, `table:has(#${id}) tbody tr:nth-child(3) > th`]),
      ];
      // The footer's own links would hold a link in a link.
      await page.evaluate(() => {
        for (const a of document.querySelectorAll("footer nav a")) a.removeAttribute("href");
      });
      await probe(page, together.flatMap(([name, top, end]): [string, string][] => [[`${name}-top`, top], [`${name}-end`, end]]));
      // Where the sheets end depends on what comes before, so the same page is printed with more and more room over it.
      for (let room = 0; room < 700; room += 100) {
        await page.evaluate((px) => {
          for (const s of ["#board", "#map-table", "footer"]) (document.querySelector(s) as HTMLElement).style.marginBlockStart = `${px}px`;
        }, room);
        const sheets = sheetsOf(await page.pdf({ format, landscape, margin: MARGIN }));
        expect(Object.keys(sheets)).toHaveLength(2 * together.length);
        const cut = together.map(([name]) => name).filter((n) => new Set([...(sheets[`${n}-top`] ?? []), ...(sheets[`${n}-end`] ?? [])]).size !== 1);
        expect(cut, `with ${room} px more`).toEqual([]);
      }
    });
  }
}

test("on landscape paper the map's steps use the sheet's width, not a narrow column beside nothing", async ({ page }) => {
  await page.setViewportSize({ width: 1047, height: 718 });
  await page.emulateMedia({ media: "print" });
  await page.goto("/");
  await expect(page.locator('main > [data-load="ready"]')).toHaveCount(5);
  const { steps, body, below } = await page.evaluate(() => {
    const box = (s: string) => (document.querySelector(s) as Element).getBoundingClientRect();
    return { steps: box(".map-steps").width, body: box(".map-body").width, below: box(".map-steps").top >= box(".map-pin").bottom };
  });
  expect(below).toBe(true);
  expect(steps).toBeGreaterThan(0.9 * body);
});

test("on paper a link gives its address, buttons that only work on a screen are left out, and the key keeps its title", async ({ page }) => {
  await page.goto("/");
  await expect(page.locator('main > [data-load="ready"]')).toHaveCount(5);
  const title = page.locator(".map-legend-title");
  await page.locator('li[data-step="1"]').evaluate((el) => el.scrollIntoView({ block: "center", behavior: "instant" }));
  await page.locator(".map-picker").focus();
  await page.keyboard.press("ArrowDown");
  await expect(page.locator(".map-callout")).toBeVisible();
  await page.emulateMedia({ media: "print" });
  const links = await page.locator('a[href^="http"]').evaluateAll((all) =>
    all.map((a) => [getComputedStyle(a, "::after").content.includes(a.getAttribute("href") ?? "-"), a.textContent]),
  );
  expect(links.length).toBeGreaterThanOrEqual(20);
  expect(links.filter(([shown]) => !shown)).toEqual([]);
  await expect(page.getByRole("button", { name: "Show the figures as a table" })).toBeHidden();
  const callout = await page.locator(".map-callout").boundingBox();
  const words = await title.boundingBox();
  expect((callout?.y ?? 0) + (callout?.height ?? 0)).toBeLessThanOrEqual(words?.y ?? 0);
  expect(await page.locator(".map-picker").evaluate((el) => getComputedStyle(el).outlineStyle)).toBe("none");
  await page.emulateMedia({ media: "screen" });
  expect(await page.locator("footer a").first().evaluate((a) => getComputedStyle(a, "::after").content)).toBe("none");
});

test("a section that did not load prints no Retry button", async ({ page }) => {
  await page.route("**/data/*.json", (route) => route.abort());
  await page.goto("/");
  await expect(page.getByRole("button", { name: "Retry" })).toHaveCount(5);
  await page.emulateMedia({ media: "print" });
  await expect(page.getByRole("button", { name: "Retry" }).first()).toBeHidden();
});
