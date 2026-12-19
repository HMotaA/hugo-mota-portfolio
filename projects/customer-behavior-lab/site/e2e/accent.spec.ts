import { expect, test, type Page } from "@playwright/test";

/** F3 at its minimum (M7 A2, amendment 5): the gold accent marks one thing per chapter. Every page keeps the
 * current-chapter nav pill and the focus ring; besides those, the only visible element painted in the accent is the
 * chapter's one element from the A2 design review's list. Chapter 5's decision (the leading channel's label and
 * ellipse) is drawn on its canvas, so its page has no gold element in the DOM. */

const GOLD = "rgb(248, 202, 101)";

/** Every visible element outside the nav whose text, background, border, outline, fill or stroke is the accent,
 * as "tag.class: text". */
async function goldElements(page: Page): Promise<string[]> {
  return page.evaluate((gold) => {
    const props = ["color", "background-color", "border-top-color", "border-right-color", "border-bottom-color",
      "border-left-color", "outline-color", "fill", "stroke"] as const;
    const out: string[] = [];
    for (const el of Array.from(document.querySelectorAll<HTMLElement | SVGElement>("body *"))) {
      if (el.closest("nav.chapters, .skip, .fps")) continue;
      if (!(el as Element).checkVisibility({ checkOpacity: true, checkVisibilityCSS: true })) continue;
      const cs = getComputedStyle(el);
      const painted = props.filter((p) => {
        const v = cs.getPropertyValue(p);
        if (!v.includes(gold)) return false;
        if (p.startsWith("border") && cs.getPropertyValue(p.replace("color", "width")) === "0px") return false;
        if (p === "outline-color" && cs.outlineStyle === "none") return false;
        if ((p === "fill" || p === "stroke") && !(el instanceof SVGElement)) return false;
        if (p === "color" && !Array.from(el.childNodes).some((n) => n.nodeType === 3 && n.textContent?.trim())) return false;
        return true;
      });
      if (painted.length === 0) continue;
      const cls = typeof el.className === "string" && el.className ? `.${el.className.split(" ")[0]}` : "";
      out.push(`${el.tagName.toLowerCase()}${cls}: ${(el.textContent ?? "").trim().slice(0, 40)}`);
    }
    return out;
  }, GOLD);
}

const CHAPTERS: [string, string, string[]][] = [
  ["/", ".nextch a", ["a: Chapter 2: Ten kinds of people →"]],
  ["/types", ".nextch a", ["a: Chapter 3"]],
  ["/persona", ".nextch a", ["a: Chapter 4"]],
  ["/why", ".nextch a", ["a: Chapter 5"]],
  ["/try?type=3", ".nextch a", []],
  ["/trust", ".nextch a", ["a: Chapter 7"]],
  ["/built", ".next a", ["a: Chapter 6"]],
];

test.describe("the accent marks one thing per chapter (F3)", () => {
  for (const [path, ready, expected] of CHAPTERS) {
    test(`${path}: ${expected.length ? "only the chapter's one element is gold" : "no gold in the page itself"}`, async ({ page }) => {
      await page.setViewportSize({ width: 1440, height: 900 });
      await page.goto(path);
      await expect(page.locator(ready).first()).toBeVisible({ timeout: 20_000 });
      await page.mouse.move(1, 1);
      const gold = await goldElements(page);
      expect(gold.length, gold.join("\n")).toBe(expected.length);
      expected.forEach((start, i) => expect(gold[i]).toContain(start));
      // the nav pill keeps the accent on every chapter
      await expect(page.locator('nav.chapters a[aria-current="page"]')).toHaveCSS("background-color", GOLD);
    });
  }

  test("a chosen type is marked without the accent: chapter 1's list and galaxy label, chapter 2's card", async ({ page }) => {
    await page.setViewportSize({ width: 1440, height: 900 });
    await page.goto("/");
    await page.locator(".typelist button").first().click();
    await expect(page.locator(".typelist button[aria-pressed='true']")).toHaveCount(1);
    await expect(page.locator(".labels button.sel")).toHaveCount(1, { timeout: 20_000 });
    await page.mouse.move(1, 1);
    expect(await goldElements(page)).toEqual([expect.stringContaining("a: Chapter 2")]);
    await page.goto("/types");
    await page.locator(".tcard").first().click();
    await expect(page.locator(".tcard[aria-pressed='true']")).toHaveCount(1);
    await page.mouse.move(1, 1);
    expect(await goldElements(page)).toEqual([expect.stringContaining("a: Chapter 3")]);
  });

  test("a caveat says so in words, not only by a coloured border", async ({ page }) => {
    await page.goto("/persona");
    const caveat = page.locator(".honest").first();
    await expect(caveat).toBeVisible({ timeout: 20_000 });
    expect(await caveat.evaluate((el) => getComputedStyle(el, "::before").content)).toBe('"Caveat"');
  });
});
