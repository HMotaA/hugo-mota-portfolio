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
      expect(m.navHeight, `${path}: the bar stays at most 64 px tall`).toBeLessThanOrEqual(64);
      expect(m.fontPx).toBeGreaterThanOrEqual(11);
    }
  });
}

test("every chapter link keeps its full name for screen readers, at phone width", async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 800 });
  await page.goto("/");
  const nav = page.getByRole("navigation", { name: "Chapters" });
  for (const [i, [, name]] of CHAPTERS.entries()) await expect(nav.getByRole("link", { name: new RegExp(`^${i + 1}\\s?${name.replace(/[?.]/g, "\\$&")}$`) })).toHaveCount(1);
});
