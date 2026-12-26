import type { Page } from "@playwright/test";

/**
 * The share of each map step's text lines that can be read: a line counts when, scrolled near the bottom, the middle or
 * the top of the screen, it is the topmost thing there. 1 means the whole paragraph can be read.
 */
export async function readableShares(page: Page): Promise<number[]> {
  return page.evaluate(async () => {
    const frame = () => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)));
    const shares: number[] = [];
    for (const p of document.querySelectorAll(".map-steps > li > p")) {
      const lineHeight = parseFloat(getComputedStyle(p).lineHeight);
      const lines = Math.round(p.getBoundingClientRect().height / lineHeight);
      let read = 0;
      for (let i = 0; i < lines; i++) {
        for (const at of [0.85, 0.5, 0.15]) {
          const y = () => p.getBoundingClientRect().top + (i + 0.5) * lineHeight;
          window.scrollBy(0, y() - at * window.innerHeight);
          await frame();
          const hit = document.elementFromPoint(p.getBoundingClientRect().left + 24, y());
          if (hit === p) {
            read += 1;
            break;
          }
        }
      }
      shares.push(lines === 0 ? 0 : read / lines);
    }
    return shares;
  });
}
