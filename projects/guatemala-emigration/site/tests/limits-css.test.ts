// Source checks for site/src/limits/limits.css (M8, B-107): the rules a jsdom render cannot see.
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { describe, expect, it } from "vitest";

const css = readFileSync(resolve(process.cwd(), "src/limits/limits.css"), "utf8");

describe("limits.css", () => {
  it("closes the page at reading width under a heavier ink rule", () => {
    expect(css).toContain(".limits {\n  max-width: var(--space-measure);\n  padding-top: var(--space-sm);\n  border-top: 2px solid var(--ink);\n}");
  });

  it("pads each method link into a 44 px target, inline so its bullet stays by the first line", () => {
    expect(css).toContain(".limits-method a {\n  padding-block: calc((var(--space-target-min) - 1em) / 2);\n}");
  });

  it("uses no raw colour and no accent", () => {
    expect(css).not.toMatch(/#[0-9a-fA-F]{3,8}\b|rgb\(|hsl\(|oklch\(/);
    expect(css).not.toContain("--accent");
  });
});
