// A cold load of /#desk and the like (M9): the browser looks for the section before React has drawn it, and the
// sections above it still grow as their data loads, so the page scrolls to it once those have settled.

// A reader who does any of these has taken over; the page must not move under them.
const TAKEOVER = ["wheel", "touchmove", "pointerdown", "keydown", "hashchange"] as const;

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

/** Scrolls once, at once (no smooth motion), to the address's section when it can no longer move; returns a cancel. */
export function scrollToHashTarget(root: HTMLElement): () => void {
  const id = window.location.hash.slice(1);
  if (id === "") return () => undefined;
  let stopped = false;
  const observer = new MutationObserver(check);
  const stop = () => {
    stopped = true;
    observer.disconnect();
    for (const type of TAKEOVER) window.removeEventListener(type, stop);
  };
  function check(): void {
    const target = document.getElementById(id);
    if (target === null || canStillMove(root, target)) return;
    observer.disconnect();
    // Measuring lays the page out, which starts the web fonts it needs; they too move the target when they arrive.
    target.getBoundingClientRect();
    void document.fonts.ready.then(() => {
      if (!stopped && !scrolledElsewhere(target)) {
        target.scrollIntoView({ behavior: "instant", block: "start" });
        // Going to the address again makes the next Tab start at the section; it focuses nothing, so no ring shows.
        window.location.replace(window.location.hash);
      }
      stop();
    });
  }
  for (const type of TAKEOVER) window.addEventListener(type, stop, { passive: true });
  observer.observe(root, { childList: true, subtree: true, attributeFilter: ["data-load"] });
  check();
  return stop;
}
