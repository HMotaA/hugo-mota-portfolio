import type { Page } from "@playwright/test";

// Every visible text on the page smaller than `min` px, as "<size> px: <first 30 characters>". SVG text is measured at
// its size on screen. Text hidden from screen readers (aria-hidden) still counts, since people read it by sight (F9);
// text nobody can see (no box, visibility hidden, or inside something fully transparent) does not.
export async function smallText(page: Page, min = 11): Promise<string[]> {
  return page.evaluate((floor) => {
    const found: string[] = [];
    const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
    for (let n = walker.nextNode(); n; n = walker.nextNode()) {
      const el = n.parentElement;
      if (!el || !n.textContent?.trim()) continue;
      const r = el.getBoundingClientRect();
      const s = getComputedStyle(el);
      if (!r.width || !r.height || s.visibility === "hidden") continue;
      let transparent = false;
      for (let a: Element | null = el; a; a = a.parentElement) if (getComputedStyle(a).opacity === "0") transparent = true;
      if (transparent) continue;
      let px = parseFloat(s.fontSize);
      if (el instanceof SVGElement) {
        const m = el.getScreenCTM();
        if (m) px *= Math.hypot(m.a, m.b);
      }
      if (px < floor) found.push(`${px.toFixed(1)} px: ${n.textContent.trim().slice(0, 30)}`);
    }
    return found;
  }, min);
}
