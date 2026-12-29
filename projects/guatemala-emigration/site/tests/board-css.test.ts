// Source checks for site/src/board/board.css and the lede style (M8, B-095): the rules a jsdom render cannot see.
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { describe, expect, it } from "vitest";

const css = readFileSync(resolve(process.cwd(), "src/board/board.css"), "utf8");
const page = readFileSync(resolve(process.cwd(), "src/styles.css"), "utf8");

/** The declarations of the first top-level rule whose selector is exactly `selector`. */
function rule(text: string, selector: string): string {
  const at = text.indexOf(`\n${selector} {`);
  if (at < 0) return "";
  const open = text.indexOf("{", at);
  return text.slice(open + 1, text.indexOf("}", open)).trim();
}

describe("board.css", () => {
  it("draws the board as off-white on near-black from the tokens", () => {
    expect(css).toContain(".board,\n.board-blank {");
    const panel = rule(css, ".board-blank");
    expect(panel).toContain("background: var(--ink);");
    expect(panel).toContain("color: var(--surface);");
    expect(panel).toContain("font-family: var(--font-data-family);");
    expect(panel).toContain("font-size: var(--font-lede-size);");
  });

  it("right-aligns the share and the count, headers included", () => {
    expect(css).toContain(
      ".board td:nth-child(2),\n.board td:nth-child(3),\n.board thead th:nth-child(2),\n.board thead th:nth-child(3) {\n  text-align: right;\n}",
    );
  });

  it("keeps the caption readable on the page, outside the dark panel", () => {
    expect(rule(css, ".board caption")).toContain("color: var(--ink);");
  });

  it("flips each row in once with the enter motion tokens, and not at all under reduced motion", () => {
    expect(rule(css, ".board-row")).toBe(
      "animation: board-flip var(--motion-enter-duration) var(--motion-enter-easing) both;",
    );
    expect(css).toContain("@keyframes board-flip {");
    expect(css).toMatch(/@media \(prefers-reduced-motion: reduce\) \{\s*\.board-row \{\s*animation: none;\s*\}\s*\}/);
  });

  it("turns the rows in without fading them, so no letter passes through a low contrast (M10)", () => {
    const flip = css.slice(css.indexOf("@keyframes board-flip"), css.indexOf(".board-blank {\n  display"));
    expect(flip).toContain("rotateX(90deg)");
    expect(flip).not.toContain("opacity");
  });

  it("hides the count column and steps the type down to body size on phones", () => {
    expect(css).toMatch(
      /@media \(max-width: 600px\) \{\s*\.board-count \{\s*display: none;\s*\}\s*\.board,\s*\.board-blank \{\s*font-size: var\(--font-body-size\);\s*\}\s*\}/,
    );
  });

  it("tightens the board's cells and type on the narrowest phones, after the 600 px rule (B-112)", () => {
    expect(css.endsWith(
      "/* On the narrowest phones (320 px, WCAG reflow) the board tightens its cells and type so it fits without\n" +
        "   sideways scroll. */\n" +
        "@media (max-width: 360px) {\n  .board th,\n  .board td {\n    padding-inline: var(--space-xs);\n  }\n\n" +
        "  .board,\n  .board-blank {\n    font-size: var(--font-small-size);\n  }\n}\n",
    )).toBe(true);
    expect(css.indexOf("@media (max-width: 600px)")).toBeLessThan(css.indexOf("@media (max-width: 360px)"));
  });

  it("uses no raw colour", () => {
    expect(css).not.toMatch(/#[0-9a-fA-F]{3,8}\b|rgb\(|hsl\(|oklch\(/);
  });
});

describe("styles.css lede", () => {
  it("sets the lede in the lede type at the reading measure", () => {
    const lede = rule(page, ".lede");
    expect(lede).toContain("font-size: var(--font-lede-size);");
    expect(lede).toContain("max-width: var(--space-measure);");
  });
});
