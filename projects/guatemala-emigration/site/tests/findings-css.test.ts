// Source checks for site/src/findings/findings.css (M8, B-106): the rules a jsdom render cannot see.
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { describe, expect, it } from "vitest";

const css = readFileSync(resolve(process.cwd(), "src/findings/findings.css"), "utf8");

describe("findings.css", () => {
  it("keeps every finding and its sentences at reading width, and widens only the one with the table", () => {
    expect(css).toContain(".finding {\n  max-width: var(--space-measure);");
    expect(css).toContain(".finding > p {\n  max-width: var(--space-measure);\n}");
    expect(css).toContain(".finding:has(.findings-table) {\n  max-width: 60rem;\n}");
  });

  it("rules each finding and each table row with the rule colour", () => {
    expect(css).toContain("border-top: 1px solid var(--rule);");
    expect(css).toContain("border-bottom: 1px solid var(--rule);");
  });

  it("keeps the odds ratio on one line on wide screens and stacks the rows on phones, each value by its heading, in the last block", () => {
    expect(css).toContain(".findings-table td:nth-child(2) {\n  white-space: nowrap;\n}");
    const phone = css.slice(css.lastIndexOf("@media (max-width: 600px)"));
    expect(phone).toContain(".findings-table td:nth-child(2) {\n    white-space: normal;\n  }");
    expect(phone).toContain('.findings-table td::before {\n    content: attr(data-label) / "";');
    expect(css).not.toContain("overflow-x");
    expect(css.trimEnd().endsWith("}\n}")).toBe(true);
  });

  it("uses no raw colour and no accent", () => {
    expect(css).not.toMatch(/#[0-9a-fA-F]{3,8}\b|rgb\(|hsl\(|oklch\(/);
    expect(css).not.toContain("--accent");
  });
});
