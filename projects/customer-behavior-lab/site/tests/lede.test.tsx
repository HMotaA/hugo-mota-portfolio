/** M7 A2, F2 (amendment 4), found while merging main into m7-a2-copy: e2e/galaxy-legibility.spec.ts now reads each
 * word's real colour, and the chapter-1 lede in dust grey had one word 10.1% under 3:1 at 1,024 px (bar 10%). In star
 * white with the same halo the worst lede word is 1.7%. A source scan, so the rule can't slip back unseen. */
import { expect, test } from "vitest";
import CSS from "../src/styles.css?raw";

/** The declarations of the rule with exactly this selector, comments removed; undefined when there is none. */
function rule(css: string, selector: string): string | undefined {
  const clean = css.replace(/\/\*[\s\S]*?\*\//g, "");
  for (const m of clean.matchAll(/([^{}]+)\{([^{}]*)\}/g)) if ((m[1] ?? "").trim() === selector) return m[2];
  return undefined;
}

test("the lede over the galaxy is star white, with its halo", () => {
  const decl = rule(CSS, ".copy .lede") ?? "";
  expect(decl).toMatch(/(^|;)\s*color:\s*var\(--star\)/);
  expect(decl).toContain("text-shadow: 0 0 6px var(--night)");
});

test("the scan sees the old dust lede (a check that can't fail is a bug)", () => {
  const old = CSS.replace(/\.copy \.lede \{[^}]*\}/, ".copy .lede { max-width: 30ch; margin: 0; text-shadow: 0 0 6px var(--night) }");
  expect(rule(old, ".copy .lede") ?? "").not.toMatch(/(^|;)\s*color:\s*var\(--star\)/);
});
