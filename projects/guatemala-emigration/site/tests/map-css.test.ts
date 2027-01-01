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

  it("keeps the map and legend above the step text on phones, compact enough for a 667 px screen", () => {
    const phone = css.slice(css.lastIndexOf("@media (max-width: 820px)"));
    expect(phone).toContain(".map-pin {\n    z-index: 3;\n    padding-block-start: var(--space-sm);");
    // Text that scrolls under the pinned block passes a line with some space over it, not the block's last words.
    expect(phone).toContain("padding-block-end: var(--space-sm);\n    border-block-end: 1px solid var(--rule);\n  }");
    expect(phone).toContain(".map-stage {\n    max-height: calc(32vh - var(--space-sm) - 1rem);\n    overflow: visible;\n  }");
    expect(phone).toContain(".map-names,\n  .map-bar-count {\n    display: none;\n  }");
    expect(phone).toContain(
      ".map-legend p,\n  .map-legend ol,\n  .map-legend ul {\n    margin-block: var(--space-xs);\n  }",
    );
  });
});
