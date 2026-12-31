// A cold load of /#desk and the like (M9): the browser looks for the section before React has drawn it, and the
// sections above it still grow as their data loads. So the page opens on the section, before anything is painted, and
// holds it there while they grow; once they have settled it goes there a last time. A reload or a step back in the
// history has a position of its own, which the browser restores: there the page waits until all has settled.

// A reader who does any of these has taken over; the page must not move under them.
export const TAKEOVER = ["wheel", "touchmove", "pointerdown", "keydown", "hashchange"] as const;

/** Whether a section at or above `target` still waits for its data, so `target` can still move. */
function canStillMove(root: HTMLElement, target: Element): boolean {
  return [...root.querySelectorAll('[data-load="loading"]')].some(
    (s) => (target.compareDocumentPosition(s) & Node.DOCUMENT_POSITION_FOLLOWING) === 0,
  );
}

/** Whether the page has been scrolled somewhere other than to `target` (a dragged scrollbar, a restored position).
    A target sits under the section bar where that stays on the screen: the page's scroll padding. */
function scrolledElsewhere(target: Element): boolean {
  const bar = parseFloat(getComputedStyle(document.documentElement).scrollPaddingTop) || 0;
  return window.scrollY > 0 && Math.abs(target.getBoundingClientRect().top - bar) > 1;
}

/** Whether the reader followed or typed an address, rather than reloading or stepping back to a page already read. */
function freshVisit(): boolean {
  const [visit] = performance.getEntriesByType("navigation") as PerformanceNavigationTiming[];
  return visit?.type === "navigate";
}

interface Hold {
  place: () => void;
  release: () => void;
}

/** Puts `target` where the address wants it and keeps it there while the page above it grows, before each paint.
    `onLeave` runs when the page scrolls away from it without having grown: the reader dragged the scrollbar. */
function holdInPlace(root: HTMLElement, target: HTMLElement, onLeave: () => void): Hold {
  let top = 0;
  let height = 0;
  const place = () => {
    target.scrollIntoView({ behavior: "instant", block: "start" });
    top = target.getBoundingClientRect().top;
    height = root.offsetHeight;
  };
  const watch = () => {
    if (root.offsetHeight === height && Math.abs(target.getBoundingClientRect().top - top) > 1) onLeave();
  };
  const grown = new ResizeObserver(place);
  // While it is held, the section fills the screen and what comes after it stays out of sight (styles.css).
  target.dataset.opening = "";
  place();
  grown.observe(root);
  window.addEventListener("scroll", watch, { passive: true });
  const release = () => {
    delete target.dataset.opening;
    grown.disconnect();
    window.removeEventListener("scroll", watch);
  };
  return { place, release };
}

/** Goes to the address's section at once (no smooth motion) and stays until it can no longer move; returns a cancel. */
export function scrollToHashTarget(root: HTMLElement): () => void {
  const id = window.location.hash.slice(1);
  if (id === "") return () => undefined;
  let stopped = false;
  let hold: Hold | undefined;
  const observer = new MutationObserver(check);
  const stop = () => {
    stopped = true;
    observer.disconnect();
    hold?.release();
    for (const type of TAKEOVER) window.removeEventListener(type, stop);
  };
  function check(): void {
    const target = document.getElementById(id);
    if (target === null) return;
    if (hold !== undefined) hold.place();
    else if (window.scrollY === 0 && freshVisit()) hold = holdInPlace(root, target, stop);
    if (canStillMove(root, target)) return;
    observer.disconnect();
    // Measuring lays the page out, which starts the web fonts it needs; they too move the target when they arrive.
    target.getBoundingClientRect();
    void document.fonts.ready.then(() => {
      if (!stopped && (hold !== undefined || !scrolledElsewhere(target))) {
        target.scrollIntoView({ behavior: "instant", block: "start" });
        // Going to the address again makes the next Tab start at the section; it focuses nothing, so no ring shows.
        window.location.replace(window.location.hash);
      }
      // Two frames on, once this last move is painted: only then does what comes after the section show.
      if (hold === undefined) stop();
      else requestAnimationFrame(() => requestAnimationFrame(stop));
    });
  }
  for (const type of TAKEOVER) window.addEventListener(type, stop, { passive: true });
  observer.observe(root, { childList: true, subtree: true, attributeFilter: ["data-load"] });
  check();
  return stop;
}
