import { expect, test, type Page } from "@playwright/test";

// M7 A2, F2 (plan section 5, amendment 4): chapter 1's words stay readable while the galaxy turns. With reduced motion the
// galaxy rests at the opening view; the test turns it by dragging (0.008 rad a pixel, src/galaxy/view.ts), an eighth of
// a turn (about 98 px) at a time, so 8 frames cover one full turn without drawing every frame of the spin. In each frame the text is made transparent (its halo kept) and every word's box is compared with the word's own
// colour: more than 10% of a word under 3:1 in any frame fails.
const EIGHTH_PX = Math.round((2 * Math.PI) / 8 / 0.008);
const COLOURS: Record<string, [number, number, number]> = { q: [248, 202, 101], eyebrow: [163, 172, 184], chip: [163, 172, 184] };
const STAR: [number, number, number] = [234, 239, 245];

interface Word { cls: string; text: string; x: number; y: number; w: number; h: number }

async function words(page: Page): Promise<Word[]> {
  return page.evaluate(() => {
    const out: { cls: string; text: string; x: number; y: number; w: number; h: number }[] = [];
    const copy = document.querySelector(".copy");
    if (!copy) return out;
    const walk = document.createTreeWalker(copy, NodeFilter.SHOW_TEXT);
    for (let n = walk.nextNode(); n; n = walk.nextNode()) {
      const text = n.textContent ?? "";
      const cls = n.parentElement?.className || n.parentElement?.tagName.toLowerCase() || "";
      for (const m of text.matchAll(/\S+/g)) {
        const r = document.createRange();
        r.setStart(n, m.index);
        r.setEnd(n, m.index + m[0].length);
        for (const b of r.getClientRects()) if (b.width > 2) out.push({ cls, text: m[0], x: b.left, y: b.top, w: b.width, h: b.height });
      }
    }
    return out;
  });
}

/** Share of each word's box under 3:1 against its colour, from one screenshot (decoded in the page). */
async function shares(page: Page, list: Word[]): Promise<number[]> {
  const png = (await page.screenshot()).toString("base64");
  return page.evaluate(
    async ({ png, list, colours, star }) => {
      const bm = await createImageBitmap(await (await fetch(`data:image/png;base64,${png}`)).blob());
      const c = new OffscreenCanvas(bm.width, bm.height);
      const g = c.getContext("2d");
      if (!g) return list.map(() => 1);
      g.drawImage(bm, 0, 0);
      const d = g.getImageData(0, 0, bm.width, bm.height).data;
      const f = (v: number) => { const s = v / 255; return s <= 0.03928 ? s / 12.92 : ((s + 0.055) / 1.055) ** 2.4; };
      const lum = (r: number, gg: number, b: number) => 0.2126 * f(r) + 0.7152 * f(gg) + 0.0722 * f(b);
      return list.map((w) => {
        const col = colours[w.cls.split(" ")[0] ?? ""] ?? star;
        const tl = lum(col[0], col[1], col[2]);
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
    { png, list, colours: COLOURS, star: STAR },
  );
}

test.describe("M7 A2 F2: chapter 1's words stay readable over the turning galaxy", () => {
  for (const width of [1024, 1440]) {
    test(`${width} px: no word more than 10% under 3:1 in 8 frames of one turn`, async ({ page }) => {
      test.setTimeout(120_000);
      await page.emulateMedia({ reducedMotion: "reduce" });
      await page.setViewportSize({ width, height: 900 });
      await page.goto("/");
      await page.waitForSelector(".sky canvas");
      await page.waitForTimeout(1500);
      await page.addStyleTag({ content: ".copy, .copy * { color: transparent !important } .copy .chip { border-color: transparent !important }" });
      const list = await words(page);
      expect(list.length).toBeGreaterThan(20);
      const worst = new Map<string, number>();
      for (let k = 0; k < 8; k++) {
        if (k > 0) {
          // a slow drag from an empty corner of the stage, so the release leaves almost no momentum
          const x0 = width - 80, y = 760;
          await page.mouse.move(x0, y);
          await page.mouse.down();
          await page.mouse.move(x0 - EIGHTH_PX, y, { steps: 40 });
          await page.waitForTimeout(150);
          await page.mouse.up();
          await page.waitForTimeout(600);
        }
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
