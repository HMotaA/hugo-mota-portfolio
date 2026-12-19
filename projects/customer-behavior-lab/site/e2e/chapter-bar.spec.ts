import { expect, test } from "@playwright/test";

// M7 A2, review finding 8 (brief B-097): on a phone the chapter bar showed only "1 2 3 4 5 6 7", with no chapter name and
// no site name. With the owner's names (questions of up to 39 characters, 2026-12-19) the bar shows every number and the
// current chapter's whole name at every width, wrapping on a phone, never cut and never scrolled out of sight.
const CHAPTERS = [
  ["/", "Who are the customers?"], ["/types", "Who says yes?"], ["/persona", "Why do they say no? AI personas answer"],
  ["/why", "Which channel reaches them?"], ["/try", "What would my offer do?"], ["/trust", "Did the algorithm hold up a year later?"],
  ["/built", "What's real, what's synthetic?"],
] as const;

for (const width of [320, 375, 414, 768, 1280, 1440]) {
  test(`${width} px: every number and the current chapter's whole name are in view on all 7 chapters`, async ({ page }) => {
    await page.setViewportSize({ width, height: 800 });
    for (const [path, name] of CHAPTERS) {
      await page.goto(path);
      await page.waitForLoadState("networkidle");
      const m = await page.evaluate(() => {
        const nav = document.querySelector("nav.chapters");
        const wrap = document.querySelector("nav.chapters .wrap");
        const links = [...document.querySelectorAll("nav.chapters a")];
        const cur = document.querySelector("nav.chapters a[aria-current='page']");
        const t = cur?.querySelector(".t");
        if (!nav || !wrap || !cur || !t) return null;
        const r = t.getBoundingClientRect();
        const inView = (e: Element) => { const b = e.getBoundingClientRect(); return b.left >= -0.5 && b.right <= innerWidth + 0.5; };
        return {
          overflow: wrap.scrollWidth - wrap.clientWidth,
          navHeight: nav.getBoundingClientRect().height,
          numbersInView: links.filter((a) => { const b = a.querySelector("b"); return b !== null && inView(b); }).length,
          nameText: t.textContent,
          nameShown: getComputedStyle(t).clipPath === "none" && r.width > 20,
          nameInView: inView(t),
          nameCut: t.scrollWidth - t.clientWidth,
          othersHidden: links.filter((a) => a !== cur).every((a) => (a.querySelector(".t")?.getBoundingClientRect().width ?? 0) <= 1),
          fontPx: parseFloat(getComputedStyle(t).fontSize),
        };
      });
      expect(m, path).not.toBeNull();
      if (!m) continue;
      expect(m.nameText, path).toBe(name);
      expect(m.nameShown, `${path}: the current name is shown`).toBe(true);
      expect(m.nameInView, `${path}: the current name is in view`).toBe(true);
      expect(m.nameCut, `${path}: the current name is not cut`).toBeLessThanOrEqual(1);
      expect(m.overflow, `${path}: the bar has no hidden scroll`).toBeLessThanOrEqual(1);
      expect(m.numbersInView, `${path}: all 7 numbers in view`).toBe(7);
      expect(m.othersHidden, `${path}: only the current chapter shows its name`).toBe(true);
      // B-101 tradeoff: the "All" button costs one more line on 320 px screens for the longest name (77 px measured).
      const most = width === 320 ? 80 : 64;
      expect(m.navHeight, `${path}: the bar stays at most ${most} px tall`).toBeLessThanOrEqual(most);
      expect(m.fontPx).toBeGreaterThanOrEqual(11);
    }
  });
}

test("every chapter link keeps its full name for screen readers, at phone width", async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 800 });
  await page.goto("/");
  const nav = page.getByRole("navigation", { name: "Chapters" });
  for (const [i, [, name]] of CHAPTERS.entries()) await expect(nav.getByRole("link", { name: `Chapter ${i + 1}: ${name}`, exact: true })).toHaveCount(1);
});

// Every number names its chapter on hover and on keyboard focus (accepted on the owner's delegation, 2026-12-19, when the
// bar dropped the other names at every width): a label under the bar, whole, inside the viewport.
for (const width of [375, 1280]) {
  for (const how of ["hover", "focus"] as const) {
    test(`${width} px: on ${how}, each other chapter's number shows its whole name under the bar`, async ({ page }) => {
      await page.setViewportSize({ width, height: 800 });
      await page.goto("/try");
      await page.waitForLoadState("networkidle");
      const nav = page.getByRole("navigation", { name: "Chapters" });
      for (const [i, [, name]] of CHAPTERS.entries()) {
        if (i === 4) continue;
        const link = nav.getByRole("link", { name: `Chapter ${i + 1}: ${name}`, exact: true });
        if (how === "hover") await link.hover();
        else {
          await page.keyboard.press("Escape");
          await link.focus();
          await page.keyboard.press("Shift+Tab");
          await page.keyboard.press("Tab");
        }
        const m = await link.evaluate((a) => {
          const t = a.querySelector(".t");
          const bar = document.querySelector("nav.chapters")?.getBoundingClientRect();
          if (!t || !bar) return null;
          const r = t.getBoundingClientRect();
          return { text: t.textContent, w: r.width, left: r.left, right: r.right, top: r.top, barBottom: bar.bottom, clip: getComputedStyle(t).clipPath, cut: t.scrollWidth - t.clientWidth };
        });
        expect(m, name).not.toBeNull();
        if (!m) continue;
        expect(m.text).toBe(name);
        expect(m.clip, name).toBe("none");
        expect(m.w, name).toBeGreaterThan(40);
        expect(m.left, name).toBeGreaterThanOrEqual(0);
        expect(m.right, name).toBeLessThanOrEqual(width);
        expect(m.top, name).toBeGreaterThanOrEqual(m.barBottom - 1);
        expect(m.cut, name).toBeLessThanOrEqual(1);
      }
    });
  }
}
