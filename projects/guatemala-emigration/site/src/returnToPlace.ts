// Back or reload (launch check, 2026-12-29): the browser tries to restore the reader's place before the data has made
// the page as long as it was, and left them at the top. So the page notes the place as it goes, in its own history
// entry, and returns to it once the data is in.
import { TAKEOVER } from "./hashTarget";

const place = (): number | null => {
  const state = window.history.state as { place?: unknown } | null;
  return typeof state?.place === "number" ? state.place : null;
};

/** Notes the place when scrolling rests and when the page is left (on a reload that last note comes too late to keep). */
export function notePlace(): void {
  let resting: ReturnType<typeof setTimeout> | undefined;
  const note = () => {
    const state = window.history.state as object | null;
    window.history.replaceState({ ...state, place: window.scrollY }, "");
  };
  window.addEventListener("scroll", () => {
    clearTimeout(resting);
    resting = setTimeout(note, 150);
  }, { passive: true });
  window.addEventListener("pagehide", note);
}

/** After a back, a forward or a reload, scrolls to the noted place once every section has settled, unless the reader
    has moved first. False when there is no such place: a followed or typed address. */
export function returnToPlace(root: HTMLElement): boolean {
  const [visit] = performance.getEntriesByType("navigation") as PerformanceNavigationTiming[];
  const y = place();
  if (y === null || visit === undefined || visit.type === "navigate") return false;
  const observer = new MutationObserver(check);
  let stopped = false;
  const stop = () => {
    stopped = true;
    observer.disconnect();
    for (const type of TAKEOVER) window.removeEventListener(type, stop);
  };
  function check(): void {
    if (root.querySelector("[data-load]") === null || root.querySelector('[data-load="loading"]') !== null) return;
    observer.disconnect();
    // Arriving can still move the page: the map takes the step now in view, 91 px taller on a phone. So the same again
    // in the next frames.
    const go = (left: number) => {
      if (stopped) return;
      window.scrollTo({ top: y ?? 0, behavior: "instant" });
      if (left > 0) requestAnimationFrame(() => go(left - 1));
      else stop();
    };
    go(6);
  }
  for (const type of TAKEOVER) window.addEventListener(type, stop, { passive: true });
  observer.observe(root, { childList: true, subtree: true, attributeFilter: ["data-load"] });
  check();
  return true;
}
