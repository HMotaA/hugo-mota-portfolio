import { expect, test, type Page } from "@playwright/test";
import { EIGHTH_PX, freeze, installClock, stillShot, turnBy } from "./galaxy-turn";

// M7 A2, F7 (plan section 5): every cluster on chapter 1 carries its name. At laptop and desktop widths all ten type
// labels and the four ring labels show at the opening view, inside the canvas, apart and off the text (the existing
// collision rule). Each shown type label stays readable: over 16 frozen frames of one turn (dragged a sixteenth of a
// turn at a time, as in galaxy-legibility.spec.ts, then held still by the fake clock; e2e/galaxy-turn.ts), no label has more than 10% of its box under 4.5:1 against its text colour (12 px text).
// On a phone, where not every name fits on the canvas, the list under the galaxy is the key: it names all ten types.
const STAR: [number, number, number] = [234, 239, 245];
/** Frames per turn: a sixteenth of a turn apart, so a label crossing a dense part of the galaxy is caught. */
const FRAMES = 16;

async function open(page: Page, width: number) {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.setViewportSize({ width, height: 900 });
  await installClock(page);
  await page.goto("/");
  await expect.poll(() => page.locator(".labels button[style*='translate']").count(), { timeout: 15_000 }).toBe(10);
  await freeze(page);
}

const shownLabels = (page: Page) =>
  page.evaluate(() => {
    const c = document.querySelector(".sky canvas")?.getBoundingClientRect();
    return [...document.querySelectorAll<HTMLElement>(".labels > *")].map((n) => {
      const r = n.getBoundingClientRect();
      return { text: n.textContent ?? "", tick: n.classList.contains("tick"), shown: getComputedStyle(n).visibility === "visible",
        x: r.left, y: r.top, w: r.width, h: r.height, inside: !!c && r.left >= c.left && r.right <= c.right && r.top >= c.top && r.bottom <= c.bottom };
    });
  });

test.describe("M7 A2 F7: every cluster is named", () => {
  for (const width of [1024, 1440]) {
    test(`${width} px: all ten type labels and the four ring labels show at the opening view`, async ({ page }) => {
      await open(page, width);
      const labels = await shownLabels(page);
      const hidden = labels.filter((l) => !l.shown).map((l) => l.text);
      expect(hidden).toEqual([]);
      expect(labels.filter((l) => !l.tick)).toHaveLength(10);
      expect(labels.filter((l) => l.tick)).toHaveLength(4);
      expect(labels.every((l) => l.inside)).toBe(true);
    });

    test(`${width} px: no shown type label more than 10% under 4.5:1 in 16 frozen frames of one turn`, async ({ page }) => {
      test.setTimeout(120_000);
      await open(page, width);
      await page.addStyleTag({ content: ".labels button { color: transparent !important }" });
      const worst = new Map<string, number>();
      const seen = new Map<string, number>();
      for (let k = 0; k < FRAMES; k++) {
        if (k > 0) await turnBy(page, width, EIGHTH_PX / 2);
        const png = (await stillShot(page)).toString("base64");
        const list = (await shownLabels(page)).filter((l) => l.shown && !l.tick);
        const shares = await page.evaluate(
          async ({ png, list, star }) => {
            const bm = await createImageBitmap(await (await fetch(`data:image/png;base64,${png}`)).blob());
            const c = new OffscreenCanvas(bm.width, bm.height);
            const g = c.getContext("2d");
            if (!g) return list.map(() => 1);
            g.drawImage(bm, 0, 0);
            const d = g.getImageData(0, 0, bm.width, bm.height).data;
            const f = (v: number) => { const s = v / 255; return s <= 0.03928 ? s / 12.92 : ((s + 0.055) / 1.055) ** 2.4; };
            const lum = (r: number, gg: number, b: number) => 0.2126 * f(r) + 0.7152 * f(gg) + 0.0722 * f(b);
            const tl = lum(star[0], star[1], star[2]);
            return list.map((w) => {
              let bad = 0, all = 0;
              for (let y = Math.max(0, Math.ceil(w.y + 2)); y < Math.min(bm.height, Math.floor(w.y + w.h - 2)); y += 2)
                for (let x = Math.max(0, Math.ceil(w.x + 6)); x < Math.min(bm.width, Math.floor(w.x + w.w - 6)); x += 2) {
                  const i = (y * bm.width + x) * 4;
                  const bl = lum(d[i] ?? 0, d[i + 1] ?? 0, d[i + 2] ?? 0);
                  all++;
                  if ((Math.max(tl, bl) + 0.05) / (Math.min(tl, bl) + 0.05) < 4.5) bad++;
                }
              return all ? bad / all : 0;
            });
          },
          { png, list, star: STAR },
        );
        list.forEach((l, i) => {
          worst.set(l.text, Math.max(worst.get(l.text) ?? 0, shares[i] ?? 1));
          seen.set(l.text, (seen.get(l.text) ?? 0) + 1);
        });
      }
      const [top, share] = [...worst].sort((a, b) => b[1] - a[1])[0] ?? ["none", 0];
      const shown = [...seen].map(([k, n]) => `${k} ${n}/${FRAMES}`).join(", ");
      test.info().annotations.push({ type: "worst label", description: `${top}: ${(share * 100).toFixed(1)}% under 4.5:1 (bar 10%)` });
      test.info().annotations.push({ type: "frames shown", description: shown });
      console.log(`${width} px worst label: ${top}: ${(share * 100).toFixed(1)}% under 4.5:1 (bar 10%); frames shown: ${shown}`);
      expect([...worst].filter(([, s]) => s > 0.1).map(([k, s]) => `${k}: ${(s * 100).toFixed(1)}%`)).toEqual([]);
    });
  }

  test("375 px: the list under the galaxy is the key and names all ten types", async ({ page }) => {
    await open(page, 375);
    const names = await page.locator(".labels button").allTextContents();
    expect(names).toHaveLength(10);
    const list = page.locator(".meet .dock");
    for (const name of names) await expect(list.getByRole("button", { name: new RegExp(name) })).toHaveCount(1);
  });
});
