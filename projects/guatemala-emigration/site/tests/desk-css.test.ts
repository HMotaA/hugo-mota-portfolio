// Source checks for site/src/desk/desk.css (M8, B-100): the rules a jsdom render cannot see.
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { describe, expect, it } from "vitest";

const css = readFileSync(resolve(process.cwd(), "src/desk/desk.css"), "utf8");

describe("desk.css", () => {
  it("lays the tickets out in columns that collapse to one on a phone", () => {
    expect(css).toContain("grid-template-columns: repeat(auto-fill, minmax(min(100%, 20rem), 1fr));");
  });

  it("gives every ticket a 44 px target and plain ink on the page colour", () => {
    expect(css).toContain("min-height: var(--space-target-min);");
    expect(css).toContain("color: var(--ink);\n  background: var(--surface);");
  });

  it("marks only the open ticket and its answer with the accent rule, and opens it across the row", () => {
    expect(css).toContain('.desk-ticket > button[aria-expanded="true"] {\n  border-left-color: var(--accent);\n}');
    expect(css).toContain('.desk-ticket:has(> button[aria-expanded="true"]) {\n  grid-column: 1 / -1;\n}');
    expect(css).toContain(".desk-answer {\n  padding: var(--space-sm) var(--space-md);\n  border-left: 2px solid var(--accent);");
    expect(css).not.toMatch(/background(-color)?: var\(--accent\)/);
    expect(css).not.toMatch(/(^|[^-])color: var\(--accent\)/m);
  });

  it("draws badges as outlined words, never colour alone", () => {
    expect(css).toContain(".badge {\n  display: inline-block;");
    expect(css).toContain("border: 1px solid var(--ink);\n  border-radius: var(--radius-pill);");
  });

  it("breaks long queries anywhere so a source never overflows", () => {
    expect(css).toContain("overflow-wrap: anywhere;");
  });

  it("tightens the ticket padding on phones, in the last block", () => {
    const phone = css.slice(css.lastIndexOf("@media (max-width: 600px)"));
    expect(phone).toContain(".desk-ticket > button,\n  .desk-answer {\n    padding-inline: var(--space-sm);\n  }");
    expect(css.trimEnd().endsWith("}\n}")).toBe(true);
  });

  it("uses no raw colour", () => {
    expect(css).not.toMatch(/#[0-9a-fA-F]{3,8}\b|rgb\(|hsl\(|oklch\(/);
  });
});
