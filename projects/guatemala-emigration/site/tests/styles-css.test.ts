// Source checks for site/src/styles.css (M8, B-108): the skip link, the section row and the plain buttons.
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { describe, expect, it } from "vitest";

const css = readFileSync(resolve(process.cwd(), "src/styles.css"), "utf8");
const findings = readFileSync(resolve(process.cwd(), "src/findings/findings.css"), "utf8");

describe("styles.css", () => {
  it("hides the skip link above the page until it takes focus", () => {
    expect(css).toContain("  transform: translateY(-200%);\n}");
    expect(css).toContain(".skip-link:focus {\n  transform: none;\n}");
    expect(css).toContain("  background: var(--surface);\n  transform");
  });

  it("lays the sections out as one wrapping row of labels with no numbers, each link padded into a target", () => {
    expect(css).toContain("nav ol {\n  display: flex;\n  flex-wrap: wrap;");
    expect(css).toContain("  list-style: none;\n  font-family: var(--font-label-family);");
    expect(css).toContain("nav a {\n  display: inline-block;\n  padding-block: calc((var(--space-target-min) - 1lh) / 2);\n}");
  });

  it("gives plain buttons a 44 px target from tokens, at zero specificity so component rules win", () => {
    expect(css).toContain(":where(button) {\n  min-height: var(--space-target-min);");
    expect(css).toContain("  border: 1px solid var(--outline);\n  border-radius: var(--radius-control);");
    expect(css).toContain(":where(button):hover {\n  background: var(--state-hover);\n}");
    expect(css).not.toMatch(/^button\s*\{/m);
  });

  it("pads each finding's source link into a target", () => {
    expect(findings).toContain(".finding-source a {\n  display: inline-block;\n  padding-block: calc((var(--space-target-min) - 1lh) / 2);\n}");
  });

  it("sets h2 and h3 from the type tokens, h3 at the lede size", () => {
    expect(css).toContain(
      "h2 {\n  font-family: var(--font-heading-family);\n  font-size: var(--font-heading-size);\n" +
        "  font-weight: var(--font-heading-weight);\n  line-height: var(--font-heading-line-height);\n" +
        "  letter-spacing: var(--font-heading-letter-spacing);\n}",
    );
    expect(css).toContain(
      "h3 {\n  font-family: var(--font-heading-family);\n  font-size: var(--font-lede-size);\n" +
        "  font-weight: var(--font-heading-weight);\n  line-height: var(--font-heading-line-height);\n}",
    );
  });

  it("separates the footer trail with a slash screen readers skip, and underlines the current page more", () => {
    expect(css).toContain(
      'footer nav li + li::before {\n  content: "/" / "";\n  margin-inline-end: var(--space-md);\n' +
        "  color: var(--ink-muted);\n}",
    );
    expect(css).toContain(
      'nav a[aria-current="page"] {\n  text-decoration-thickness: var(--space-focus-ring-width);\n}',
    );
  });

  it("marks the section being read with the base's neutral pill and a heavier underline, never the accent (M10)", () => {
    expect(css).toContain('.section-nav a[aria-current="location"] > span {\n  background: var(--surface-3);\n}');
    expect(css).toContain(
      '.section-nav a[aria-current="location"] {\n  text-decoration-thickness: var(--space-focus-ring-width);\n}',
    );
    expect(css).not.toContain("--accent");
  });

  it("uses no raw colour", () => {
    expect(css).not.toMatch(/#[0-9a-fA-F]{3,8}\b|rgb\(|hsl\(|oklch\(/);
  });
});
