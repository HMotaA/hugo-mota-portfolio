/** M6b: one class name, one owner. A selector that is the whole selector of two top-level rules is two components
 * claiming one name; the later rule silently restyles the other (M6's `.fig`; `.verdict` until M6b). The same rule as
 * studio's code-audit/scripts/repo_hazards.py, kept here so CI catches the next clash. */
import { expect, test } from "vitest";
import css from "../src/styles.css?raw";

/** Every single-selector rule at the top level (rules inside @media and other at-rules are overrides, not owners). */
function topLevelSelectors(source: string): string[] {
  const text = source.replace(/\/\*[\s\S]*?\*\//g, "");
  const out: string[] = [];
  let depth = 0;
  let start = 0;
  for (let i = 0; i < text.length; i++) {
    const ch = text[i];
    if (ch === "{") {
      if (depth === 0) {
        const head = text.slice(start, i).trim();
        if (head && !head.startsWith("@") && !head.includes(",")) out.push(head.split(/\s+/).join(" "));
      }
      depth++;
    } else if (ch === "}") {
      depth--;
      if (depth === 0) start = i + 1;
    }
  }
  return out;
}

test("no selector is claimed by two top-level rules in styles.css", () => {
  const seen = new Map<string, number>();
  for (const sel of topLevelSelectors(css)) seen.set(sel, (seen.get(sel) ?? 0) + 1);
  expect([...seen].filter(([, n]) => n > 1).map(([sel]) => sel)).toEqual([]);
});

test("the checker itself finds a planted clash and lets an override pass", () => {
  expect(topLevelSelectors(".a { x: 1 } .b, .a { y: 2 } @media (max-width: 1px) { .a { z: 3 } } .a { w: 4 }"))
    .toEqual([".a", ".a"]);
});
