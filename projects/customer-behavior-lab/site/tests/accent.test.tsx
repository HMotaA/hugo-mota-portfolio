/** F3 at its minimum (M7 A2): the accent is reserved. A source scan of the stylesheet, so a new gold rule fails here
 * before it reaches a page; e2e/accent.spec.ts checks the rendered pages. */
import { cleanup, render } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { afterEach, expect, test } from "vitest";
import { NextChapter } from "../src/app/NextChapter";
import { MARK } from "../src/chapters/trustView";
import trustCharts from "../src/chapters/TrustCharts.tsx?raw";
import CSS from "../src/styles.css?raw";

afterEach(cleanup);

/** Every selector whose rule uses var(--accent), comments removed. */
function accentSelectors(css: string): string[] {
  const out: string[] = [];
  const clean = css.replace(/\/\*[\s\S]*?\*\//g, "");
  for (const m of clean.matchAll(/([^{}]+)\{([^{}]*)\}/g)) {
    if (m[2]?.includes("var(--accent)")) out.push((m[1] ?? "").trim());
  }
  return out;
}

test("the accent is used only by the nav pill, focus, the skip link, the speed meter, the hand-off links and the run button's hover", () => {
  expect(accentSelectors(CSS).sort()).toEqual([
    ".btn:hover:not(:disabled)",
    ".fps",
    ".lever label:has(input:focus-visible)",
    ".next a",
    ".nextch a",
    ".skip",
    ":focus-visible",
    'nav.chapters a[aria-current="page"]',
  ]);
});

test("the scan sees a planted gold rule (a check that can't fail is a bug)", () => {
  expect(accentSelectors(`${CSS}\n.planted { border-color: var(--accent) }`)).toContain(".planted");
  expect(accentSelectors(`${CSS}\n/* .note { color: var(--accent) } */`)).not.toContain(".note");
});

test("chapter 5's hand-off link is plain, so the decision on its fan is the chapter's one accent", () => {
  expect(CSS).toContain('.nextch[data-from="5"] a { color: var(--star); text-decoration: underline }');
  const { container } = render(
    <MemoryRouter initialEntries={["/try"]}>
      <NextChapter from={5} />
    </MemoryRouter>,
  );
  expect(container.querySelector("nav.nextch")?.getAttribute("data-from")).toBe("5");
});

test("chapter 6's 'algorithm with the types' series is a star triangle, not the accent (no gold data series)", () => {
  expect(MARK.forest_types).toEqual({ shape: "triangle", color: "var(--star)" });
  expect(trustCharts).not.toContain("var(--accent)");
});

test("a caveat is a neutral box that says Caveat, never a gold border", () => {
  expect(CSS).toMatch(/\.honest \{[^}]*border: 1px solid var\(--rule\)/);
  expect(CSS).toContain('.honest::before { content: "Caveat";');
});
