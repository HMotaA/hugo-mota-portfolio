import { expect, test, type Page } from "@playwright/test";
import { freeze, installClock, stillShot, turnEighth } from "./galaxy-turn";

// M7 A2, F2 (plan section 5, amendment 4): chapter 1's words stay readable while the galaxy turns. With reduced motion the
// galaxy rests at the opening view; the test turns it by dragging (0.008 rad a pixel, src/galaxy/view.ts), an eighth of
// a turn (about 98 px) at a time, then holds it still with the fake clock (e2e/galaxy-turn.ts), so 8 frames cover one full turn without drawing every frame of the spin. In each frame the text is made transparent (its halo kept) and every word's box is compared with the word's own
// colour: more than 10% of a word under 3:1 in any frame fails. Each word's colour is read from the page (before the text is
// made transparent), so the test follows the stylesheet instead of a copy of it.

interface Word { text: string; rgb: [number, number, number]; x: number; y: number; w: number; h: number }

async function words(page: Page): Promise<Word[]> {
  return page.evaluate(() => {
    const out: { text: string; rgb: [number, number, number]; x: number; y: number; w: number; h: number }[] = [];
    const copy = document.querySelector(".copy");
    if (!copy) return out;
    const walk = document.createTreeWalker(copy, NodeFilter.SHOW_TEXT);
    for (let n = walk.nextNode(); n; n = walk.nextNode()) {
      const text = n.textContent ?? "";
      const c = n.parentElement ? getComputedStyle(n.parentElement).color.match(/\d+(\.\d+)?/g)?.map(Number) ?? [] : [];
      const rgb: [number, number, number] = [c[0] ?? 0, c[1] ?? 0, c[2] ?? 0];
      for (const m of text.matchAll(/\S+/g)) {
        const r = document.createRange();
        r.setStart(n, m.index);
        r.setEnd(n, m.index + m[0].length);
        for (const b of r.getClientRects()) if (b.width > 2) out.push({ text: m[0], rgb, x: b.left, y: b.top, w: b.width, h: b.height });
      }
    }
    return out;
  });
}

/** Share of each word's box under 3:1 against its colour, from one screenshot (decoded in the page). */
async function shares(page: Page, list: Word[]): Promise<number[]> {
  const png = (await stillShot(page)).toString("base64");
  return page.evaluate(
    async ({ png, list }) => {
      const bm = await createImageBitmap(await (await fetch(`data:image/png;base64,${png}`)).blob());
      const c = new OffscreenCanvas(bm.width, bm.height);
      const g = c.getContext("2d");
      if (!g) return list.map(() => 1);
      g.drawImage(bm, 0, 0);
      const d = g.getImageData(0, 0, bm.width, bm.height).data;
      const f = (v: number) => { const s = v / 255; return s <= 0.03928 ? s / 12.92 : ((s + 0.055) / 1.055) ** 2.4; };
      const lum = (r: number, gg: number, b: number) => 0.2126 * f(r) + 0.7152 * f(gg) + 0.0722 * f(b);
      return list.map((w) => {
        const tl = lum(w.rgb[0], w.rgb[1], w.rgb[2]);
        let bad = 0, all = 0;
        for (let y = Math.max(0, Math.floor(w.y)); y < Math.min(bm.height, Math.ceil(w.y + w.h)); y += 2)
          for (let x = Math.max(0, Math.floor(w.x)); x < Math.min(bm.width, Math.ceil(w.x + w.w)); x += 2) {
            const i = (y * bm.width + x) * 4;
            const bl = lum(d[i] ?? 0, d[i + 1] ?? 0, d[i + 2] ?? 0);
            all++;
            if ((Math.max(tl, bl) + 0.05) / (Math.min(tl, bl) + 0.05) < 3) bad++;
          }
        return all ? bad / all : 0;
      });
    },
    { png, list },
  );
}

test.describe("M7 A2 F2: chapter 1's words stay readable over the turning galaxy", () => {
  for (const width of [1024, 1440]) {
    test(`${width} px: no word more than 10% under 3:1 in 8 frames of one turn`, async ({ page }) => {
      test.setTimeout(120_000);
      await page.emulateMedia({ reducedMotion: "reduce" });
      await page.setViewportSize({ width, height: 900 });
      await installClock(page);
      await page.goto("/");
      await page.waitForSelector(".sky canvas");
      await expect.poll(() => page.locator(".labels button[style*='translate']").count(), { timeout: 15_000 }).toBe(10);
      await freeze(page);
      const list = await words(page);
      expect(list.every((w) => w.rgb.some((v) => v > 0))).toBe(true);
      await page.addStyleTag({ content: ".copy, .copy * { color: transparent !important } .copy .chip { border-color: transparent !important }" });
      expect(list.length).toBeGreaterThan(20);
      const worst = new Map<string, number>();
      for (let k = 0; k < 8; k++) {
        if (k > 0) await turnEighth(page, width);
        (await shares(page, list)).forEach((s, i) => {
          const key = `${list[i]?.text} (y ${Math.round(list[i]?.y ?? 0)})`;
          worst.set(key, Math.max(worst.get(key) ?? 0, s));
        });
      }
      const [top, share] = [...worst].sort((a, b) => b[1] - a[1])[0] ?? ["none", 0];
      test.info().annotations.push({ type: "worst word", description: `${top}: ${(share * 100).toFixed(1)}% under 3:1 (bar 10%)` });
      console.log(`${width} px worst word: ${top}: ${(share * 100).toFixed(1)}% under 3:1 (bar 10%)`);
      const over = [...worst].filter(([, s]) => s > 0.1).map(([k, s]) => `${k}: ${(s * 100).toFixed(1)}%`);
      expect(over).toEqual([]);
    });
  }
});

test.describe("M7 A2 F2: the years stay on one line", () => {
  for (const width of [375, 1024, 1440]) {
    test(`${width} px: "2008–09" is never split`, async ({ page }) => {
      await page.setViewportSize({ width, height: 900 });
      await page.goto("/");
      const years = page.locator(".copy .lede .nowrap", { hasText: "2008–09" });
      await expect(years).toHaveCount(1);
      expect(await years.evaluate((e) => e.getClientRects().length)).toBe(1);
    });
  }
});
