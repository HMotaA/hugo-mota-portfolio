// Tests for site/src/map/map.css (M8, B-092): rules the browser test checks too, read from the source so the coder's
// final run can see them. The e2e test in site/e2e/map.spec.ts checks the computed style.
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { describe, expect, it } from "vitest";

const css = readFileSync(resolve(process.cwd(), "src/map/map.css"), "utf8");

describe("map.css", () => {
  it("gives the gap legend the band legend's list rule", () => {
    expect(css).toContain(
      ".map-legend-bands,\n.map-legend-gap {\n  display: flex;\n  flex-wrap: wrap;\n  gap: var(--space-xs) var(--space-md);\n  list-style: none;",
    );
  });

  it("keeps the phone block last, so it wins over the base rules", () => {
    const media = css.lastIndexOf("@media (max-width: 820px)");
    expect(media).toBeGreaterThan(0);
    expect(css.slice(media).match(/^\}$/gm)).toHaveLength(1);
    expect(css.trimEnd().endsWith("}")).toBe(true);
  });
});
