// Source checks for site/src/manifest/manifest.css (M8, B-098): the rules a jsdom render cannot see.
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { describe, expect, it } from "vitest";

const css = readFileSync(resolve(process.cwd(), "src/manifest/manifest.css"), "utf8");

describe("manifest.css", () => {
  it("lights a row with a 2 px accent rule on hover and focus, never an accent fill or accent text", () => {
    expect(css).toContain(".manifest-row > th {\n  border-left: 2px solid transparent;\n}");
    expect(css).toContain(
      ".manifest-row:hover > th,\n.manifest-row:focus-within > th {\n  border-left-color: var(--accent);\n}",
    );
    expect(css).not.toMatch(/background(-color)?: var\(--accent\)/);
    expect(css).not.toMatch(/(^|[^-])color: var\(--accent\)/m);
  });

  it("sweeps the rule once on load with the enter tokens, and not under reduced motion", () => {
    expect(css).toContain(
      ".manifest-row > th {\n  animation: manifest-board var(--motion-enter-duration) var(--motion-enter-easing) both;\n}",
    );
    expect(css).toMatch(/@keyframes manifest-board \{\s*from \{\s*border-left-color: var\(--accent\);\s*\}\s*to \{\s*border-left-color: transparent;\s*\}\s*\}/);
    expect(css).toMatch(/@media \(prefers-reduced-motion: reduce\) \{\s*\.manifest-row > th \{\s*animation: none;\s*\}\s*\}/);
  });

  it("marks the size warning with the warning colour and right-aligns the counts", () => {
    expect(css).toContain("border-left: 2px solid var(--warning);");
    expect(css).toContain(".manifest td {\n  text-align: right;");
  });

  it("gives the label 40% of the width on phones, the headings the label size, and ends with that block", () => {
    const phone = css.slice(css.lastIndexOf("@media (max-width: 600px)"));
    expect(phone).toContain(".manifest tbody th {\n    width: 40%;\n  }");
    expect(phone).toContain("font-size: var(--font-small-size);");
    expect(css.trimEnd().endsWith("}\n}")).toBe(true);
  });

  it("uses no raw colour", () => {
    expect(css).not.toMatch(/#[0-9a-fA-F]{3,8}\b|rgb\(|hsl\(|oklch\(/);
  });
});
