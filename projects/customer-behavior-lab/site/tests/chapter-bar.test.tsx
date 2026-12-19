/** M7 A2, review finding 8 (B-097): the chapter bar shows every number and the current chapter's name at every width;
 * on a phone the name wraps instead of hiding. A source scan; e2e/chapter-bar.spec.ts measures the bar at six widths. */
import { expect, test } from "vitest";
import CSS from "../src/styles.css?raw";

/** Each rule as [media query or "", selector, declarations], comments removed. */
function rules(css: string): [string, string, string][] {
  const clean = css.replace(/\/\*[\s\S]*?\*\//g, "");
  const out: [string, string, string][] = [];
  const top = /@media([^{]+)\{((?:[^{}]*\{[^{}]*\})*)\s*\}|([^{}@]+)\{([^{}]*)\}/g;
  for (const m of clean.matchAll(top)) {
    if (m[1] !== undefined) for (const r of (m[2] ?? "").matchAll(/([^{}]+)\{([^{}]*)\}/g)) out.push([m[1].trim(), (r[1] ?? "").trim(), r[2] ?? ""]);
    else out.push(["", (m[3] ?? "").trim(), m[4] ?? ""]);
  }
  return out;
}

const find = (css: string, media: string, selector: string) => rules(css).filter(([m, s]) => m === media && s === selector);

test("at every width, only the current chapter shows its name (no media query around the rule)", () => {
  const hide = find(CSS, "", 'nav.chapters a:not([aria-current="page"]) .t');
  expect(hide).toHaveLength(1);
  expect(hide[0]?.[2]).toContain("clip-path: inset(50%)");
  expect(rules(CSS).some(([m]) => m.includes("1279px"))).toBe(false);
});

test("on a phone the current chapter's name shows and wraps, and the bar grows to fit it", () => {
  const phone = "(max-width: 640px)";
  expect(find(CSS, phone, 'nav.chapters a[aria-current="page"] .t')).toEqual([]);
  expect(find(CSS, phone, 'nav.chapters a[aria-current="page"]')[0]?.[2]).toContain("white-space: normal");
  expect(find(CSS, phone, "nav.chapters .wrap")[0]?.[2]).toContain("height: auto");
  expect(find(CSS, phone, "nav.chapters a")[0]?.[2]).toContain("min-width: 24px");
});

test("the scan sees the old phone rule that hid the name (a check that can't fail is a bug)", () => {
  const old = `.x { color: red }\n@media (max-width: 640px) {\n  nav.chapters a[aria-current="page"] .t { clip-path: inset(50%) }\n}`;
  expect(find(old, "(max-width: 640px)", 'nav.chapters a[aria-current="page"] .t')).toHaveLength(1);
});
