// Tests for site/src/hashTarget.ts (M9): when a cold load with a hash scrolls, and when it must not. jsdom has no
// layout, so scrollIntoView is a spy; site/e2e/access.spec.ts checks where the page lands.
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { scrollToHashTarget } from "../src/hashTarget";

const scrolled = vi.fn();
let cancel: () => void = () => undefined;

/** A page of three sections, the first two still loading. */
function page(): HTMLElement {
  document.body.innerHTML =
    '<div id="root"><main><section id="a" data-load="loading"></section><section id="b" data-load="loading"></section>' +
    '<section id="c" data-load="loading"></section></main></div>';
  const root = document.getElementById("root");
  if (!root) throw new Error("no root");
  return root;
}

const settle = (id: string, state = "ready") => document.getElementById(id)?.setAttribute("data-load", state);
const tick = () => new Promise((r) => setTimeout(r, 5));

beforeEach(() => {
  Object.defineProperty(document, "fonts", { value: { ready: Promise.resolve() }, configurable: true });
  Element.prototype.scrollIntoView = function (this: Element, how) {
    scrolled(this.id, how);
  };
});

afterEach(() => {
  cancel();
  scrolled.mockClear();
  window.location.hash = "";
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
});

/** A fresh visit, as the browser reports it; the ResizeObserver only counts, for jsdom lays nothing out. */
function visit(type: string): void {
  vi.spyOn(performance, "getEntriesByType").mockReturnValue([{ type } as unknown as PerformanceEntry]);
  vi.stubGlobal("ResizeObserver", class {
    observe = () => undefined;
    disconnect = () => undefined;
  });
}

describe("scrollToHashTarget on a fresh visit", () => {
  const opening = () => document.querySelector("[data-opening]")?.id;

  it("opens on the section at once, holds it while the ones above load, and then lets go", async () => {
    visit("navigate");
    window.location.hash = "#b";
    await tick();
    cancel = scrollToHashTarget(page());
    expect(scrolled.mock.calls).toEqual([["b", { behavior: "instant", block: "start" }]]);
    expect(opening()).toBe("b");
    settle("b");
    await tick();
    expect(scrolled).toHaveBeenCalledTimes(2);
    expect(opening()).toBe("b");
    settle("a");
    await vi.waitFor(() => {
      expect(opening()).toBeUndefined();
    });
    const calls = scrolled.mock.calls.length;
    settle("c");
    await tick();
    expect(scrolled).toHaveBeenCalledTimes(calls);
  });

  it.each(["wheel", "touchmove", "pointerdown", "keydown"])("lets go at a %s and leaves the page alone", async (type) => {
    visit("navigate");
    window.location.hash = "#b";
    await tick();
    cancel = scrollToHashTarget(page());
    window.dispatchEvent(new Event(type));
    expect(opening()).toBeUndefined();
    settle("a");
    settle("b");
    await tick();
    expect(scrolled).toHaveBeenCalledTimes(1);
  });

  it("lets go when the reader drags the scrollbar", async () => {
    visit("navigate");
    window.location.hash = "#b";
    await tick();
    cancel = scrollToHashTarget(page());
    const b = document.getElementById("b");
    if (b) b.getBoundingClientRect = () => new DOMRect(0, 500, 100, 100);
    window.dispatchEvent(new Event("scroll"));
    expect(opening()).toBeUndefined();
  });

  it.each(["reload", "back_forward"])("waits for the data after a %s, which has a position of its own", async (type) => {
    visit(type);
    window.location.hash = "#b";
    await tick();
    cancel = scrollToHashTarget(page());
    expect(scrolled).not.toHaveBeenCalled();
    expect(opening()).toBeUndefined();
  });
});

describe("scrollToHashTarget", () => {
  it("scrolls once, with no smooth motion, when the target and all above it have settled, not waiting for later ones", async () => {
    window.location.hash = "#b";
    await tick();
    cancel = scrollToHashTarget(page());
    settle("b");
    await tick();
    expect(scrolled).not.toHaveBeenCalled();
    settle("a", "error");
    await tick();
    expect(scrolled.mock.calls).toEqual([["b", { behavior: "instant", block: "start" }]]);
    settle("c");
    await tick();
    expect(scrolled).toHaveBeenCalledTimes(1);
  });

  it("does nothing without a hash or with one that names nothing", async () => {
    cancel = scrollToHashTarget(page());
    for (const id of ["a", "b", "c"]) settle(id);
    await tick();
    window.location.hash = "#nowhere";
    await tick();
    cancel = scrollToHashTarget(page());
    for (const id of ["a", "b", "c"]) settle(id);
    await tick();
    expect(scrolled).not.toHaveBeenCalled();
  });

  it.each(["wheel", "touchmove", "pointerdown", "keydown"])("leaves the page alone after a %s", async (type) => {
    window.location.hash = "#b";
    await tick();
    cancel = scrollToHashTarget(page());
    window.dispatchEvent(new Event(type));
    settle("a");
    settle("b");
    await tick();
    expect(scrolled).not.toHaveBeenCalled();
  });

  it("leaves the page alone when it is already scrolled somewhere else", async () => {
    window.location.hash = "#b";
    await tick();
    vi.stubGlobal("scrollY", 300);
    const root = page();
    const b = document.getElementById("b");
    if (b) b.getBoundingClientRect = () => new DOMRect(0, 500, 100, 100);
    cancel = scrollToHashTarget(root);
    settle("a");
    settle("b");
    await tick();
    expect(scrolled).not.toHaveBeenCalled();
  });
});
