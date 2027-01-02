// Tests for site/src/keepPlace.ts (browser check, 2026-12-31); e2e/no-anchor.spec.ts drives the page without anchoring.
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { afterEach, expect, it, vi } from "vitest";
import { browserKeepsPlace, growthAbove, keepPlace, steadyRoom } from "../src/keepPlace";

afterEach(() => vi.unstubAllGlobals());

it("counts the growth of the sections wholly above the screen, and of no other", () => {
  // Two sections above grew by 500 and 300 px, which pushed the third, on the screen, down by both.
  const above = [{ top: -900, height: 700, before: 200 }, { top: -200, height: 400, before: 100 }];
  expect(growthAbove([...above, { top: 200, height: 900, before: 800 }])).toBe(800);
  // The section being read grows under the reader's eyes, and one below it.
  expect(growthAbove([{ top: -100, height: 900, before: 200 }, { top: 800, height: 900, before: 200 }])).toBe(0);
  // Nothing grew; one above got shorter.
  expect(growthAbove([{ top: -900, height: 200, before: 200 }])).toBe(0);
  expect(growthAbove([{ top: -900, height: 200, before: 260 }])).toBe(-60);
});

it("leaves the page to a browser that keeps the place itself", () => {
  const observers = vi.fn();
  vi.stubGlobal("ResizeObserver", observers);
  vi.stubGlobal("CSS", { supports: () => true });
  expect(browserKeepsPlace()).toBe(true);
  keepPlace(document.body);
  expect(observers).not.toHaveBeenCalled();
});

it("answers the growth of a section above at once, with the change that made it", async () => {
  vi.stubGlobal("CSS", { supports: () => false });
  vi.stubGlobal("ResizeObserver", vi.fn(function () { return { observe: vi.fn(), disconnect: vi.fn() }; }));
  const scrolled = vi.spyOn(window, "scrollBy").mockImplementation(() => undefined);
  const root = document.createElement("div");
  root.innerHTML = "<main><section></section></main>";
  document.body.append(root);
  const section = root.querySelector("section") as HTMLElement;
  section.getBoundingClientRect = () => new DOMRect(0, -700, 343, section.childElementCount > 0 ? 510 : 200);
  keepPlace(root);
  section.append(document.createElement("table"));
  await new Promise((r) => setTimeout(r, 0));
  expect(scrolled).toHaveBeenCalledExactlyOnceWith({ top: 310, behavior: "instant" });
  root.remove();
});

it("keeps the pinned block's room at a new step, and takes a new one when fonts or the width change it", () => {
  let changed: () => void = () => undefined;
  vi.stubGlobal("ResizeObserver", vi.fn(function (f: () => void) { changed = f; return { observe: vi.fn(), disconnect: vi.fn() }; }));
  const pin = document.createElement("div");
  let height = 201;
  pin.getBoundingClientRect = () => new DOMRect(0, 0, 343, height);
  const turned = vi.fn();
  const room = steadyRoom(pin, turned);
  height = 226; // the key's font arrives
  changed();
  height = 274;
  room.newStep();
  expect(pin.style.marginBlockEnd).toBe("-48px");
  changed(); // the step's own change of height is no change of room
  height = 201;
  room.newStep();
  expect(pin.style.marginBlockEnd).toBe("calc(1em + 25px)");
  vi.stubGlobal("innerWidth", 187); // zoomed in with two fingers: the page is as wide as before
  changed();
  expect(pin.style.marginBlockEnd).toBe("calc(1em + 25px)");
  expect(turned).not.toHaveBeenCalled();
  vi.spyOn(document.documentElement, "clientWidth", "get").mockReturnValue(812);
  height = 300;
  changed();
  expect(turned).toHaveBeenCalledTimes(1);
  expect(pin.style.marginBlockEnd).toBe("0px");
  room.newStep();
  expect(pin.style.marginBlockEnd).toBe("0px");
});

// WebKit paints nothing while the script is on its way unless the page has over 200 letters or 1,024 px of drawing: the
// words for a slow script, 150 letters, never showed.
it("gives the waiting page a drawing large enough for WebKit to paint it, off the layout and out of the tree", () => {
  const drawing = /<main class="plain-page">\s*<svg width="(\d+)" height="(\d+)" aria-hidden="true"><\/svg>/.exec(
    readFileSync(resolve(process.cwd(), "index.html"), "utf8"),
  );
  expect(Number(drawing?.[1]) * Number(drawing?.[2])).toBeGreaterThan(32 * 32);
  expect(readFileSync(resolve(process.cwd(), "src/styles.css"), "utf8")).toContain(".plain-page > svg {\n  position: absolute;\n}");
});

// WebKit rounds the height of a line down inside an inline block, so padding worked out from 1lh alone gave 43.3 px.
it("gives the links of both kinds a least height of a target", () => {
  expect(readFileSync(resolve(process.cwd(), "src/styles.css"), "utf8")).toContain(
    "nav a,\n.finding-source a {\n  box-sizing: border-box;\n  min-height: var(--space-target-min);\n}",
  );
});
