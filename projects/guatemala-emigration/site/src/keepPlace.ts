// Safari has no scroll anchoring: when something above the reader grows, the words they read move down the page. Other
// browsers hold them in place, and there nothing here runs (browser check, 2026-12-31).

/** Whether the browser itself keeps the reader's place when the page above it changes height. */
export function browserKeepsPlace(): boolean {
  return typeof CSS !== "undefined" && CSS.supports("overflow-anchor", "auto");
}

/** How far to scroll so that what is on the screen stays there: the growth of the sections that were wholly above it. */
export function growthAbove(sections: { top: number; height: number; before: number }[]): number {
  let grown = 0;
  for (const s of sections) if (s.top - grown + s.before <= 0) grown += s.height - s.before;
  return grown;
}

/** Keeps the reader's place while the sections above it load. A page that still opens on its address's section has a
    hold of its own (hashTarget.ts). */
export function keepPlace(root: HTMLElement): void {
  if (browserKeepsPlace()) return;
  const heights = new Map<Element, number>();
  const check = () => {
    const seen = [...root.querySelectorAll("main > section")].map((el) => {
      const { top, height } = el.getBoundingClientRect();
      const before = heights.get(el) ?? height;
      heights.set(el, height);
      return { top, height, before };
    });
    const grown = growthAbove(seen);
    if (grown !== 0 && root.querySelector("[data-opening]") === null) window.scrollBy({ top: grown, behavior: "instant" });
  };
  // Fonts and a turned phone change heights too, with no change to the page's elements.
  const observer = new ResizeObserver(check);
  // React draws the sections after this runs, and may replace one that failed. The growth is also answered here, at
  // once: the observer above reports it only with the next frame, and a section link followed in between, which already
  // goes to the right place, was then moved by the growth a second time (310 px, 2027-01-01).
  const watch = () => {
    for (const el of root.querySelectorAll("main > section")) observer.observe(el);
    check();
  };
  new MutationObserver(watch).observe(root, { childList: true, subtree: true });
  watch();
}

/** The map's key is taller at some steps, and the map with its key stands above the steps on narrow screens. Without
    scroll anchoring that moved the steps, which changed the step, which moved them back, over and over. So a new step
    never changes the room the block takes: its margin makes up the difference. Late fonts, a larger text or a turned
    phone may change it, and the block then keeps the new room. `onTurn` runs once the page has its new width. */
export function steadyRoom(pin: HTMLElement, onTurn: () => void): { newStep: () => void; stop: () => void } {
  const own = () => pin.getBoundingClientRect().height;
  let over = 0;
  const makeUp = (px: number) => {
    over = px;
    // The list under it has a margin of 1em, and two margins melt into the larger one.
    pin.style.marginBlockEnd = px > 0 ? `calc(${px}px + 1em)` : `${px}px`;
  };
  pin.style.display = "flow-root"; // the key's last margin counts at every step alike
  // The page's width, not the window's: zooming in with two fingers changes that one and moves nothing.
  const wide = () => document.documentElement.clientWidth;
  let width = wide();
  let room = own();
  const observer = new ResizeObserver(() => {
    const turned = wide() !== width;
    width = wide();
    if (turned) makeUp(0);
    room = own() + over;
    if (turned) onTurn();
  });
  observer.observe(pin);
  return { newStep: () => makeUp(room - own()), stop: () => observer.disconnect() };
}
