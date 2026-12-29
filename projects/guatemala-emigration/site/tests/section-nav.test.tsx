// Tests for site/src/SectionNav.tsx (M10): which section link is marked. jsdom has no layout, so the sections' places
// are set by hand; site/e2e/current-section.spec.ts checks the built page.
import { act, cleanup, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { pickSection, SectionNav } from "../src/SectionNav";

const SECTIONS = [
  { id: "a", title: "First" },
  { id: "b", title: "Second" },
  { id: "c", title: "Third" },
];
const marked = () => screen.getAllByRole("link").filter((a) => a.hasAttribute("aria-current"));

afterEach(() => {
  cleanup();
  document.body.innerHTML = "";
  window.location.hash = "";
  vi.unstubAllGlobals();
});

describe("pickSection", () => {
  it.each([
    [[300, 900, 1500], 200, false, 0],
    [[200, 900, 1500], 200, false, 0],
    [[-500, 200, 800], 200, false, 1],
    [[-500, 201, 800], 200, false, 0],
    [[-900, -400, 500], 200, true, 2],
  ] as const)("of tops %j with the line at %i, at the end %s, picks %i", (tops, line, atEnd, want) => {
    expect(pickSection(tops, line, atEnd)).toBe(want);
  });
});

describe("SectionNav", () => {
  it("marks the first section, as a place in the page, when the address names none", () => {
    window.location.hash = "#nowhere";
    render(<SectionNav sections={SECTIONS} />);
    expect(marked().map((a) => [a.textContent, a.getAttribute("aria-current")])).toEqual([["First", "location"]]);
  });

  it("marks the address's section from the first render", () => {
    window.location.hash = "#c";
    render(<SectionNav sections={SECTIONS} />);
    expect(marked().map((a) => a.textContent)).toEqual(["Third"]);
  });

  it("follows the scroll, with one link marked", () => {
    vi.stubGlobal("requestAnimationFrame", (cb: FrameRequestCallback) => {
      cb(0);
      return 0;
    });
    vi.stubGlobal("innerHeight", 600);
    vi.spyOn(document.documentElement, "scrollHeight", "get").mockReturnValue(5000);
    const tops: Record<string, number> = { a: -700, b: 100, c: 900 };
    for (const { id } of SECTIONS) {
      const el = document.body.appendChild(document.createElement("section"));
      el.id = id;
      el.getBoundingClientRect = () => new DOMRect(0, tops[id], 100, 800);
    }
    render(<SectionNav sections={SECTIONS} />);
    act(() => void window.dispatchEvent(new Event("scroll")));
    expect(marked().map((a) => a.textContent)).toEqual(["Second"]);
  });
});
