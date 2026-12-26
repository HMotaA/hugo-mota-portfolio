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
