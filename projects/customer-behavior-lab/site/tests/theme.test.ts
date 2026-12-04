import { afterEach, describe, expect, test } from "vitest";
import css from "../src/styles.css?raw";
import { applyTheme, cssVariables, THEME_STYLE_ID } from "../src/theme";
import { color } from "../src/tokens";

const code = css.replace(/\/\*[\s\S]*?\*\//g, "");
const COLOUR_LITERAL = /#[0-9a-fA-F]{3,8}\b|\b(?:rgba?|hsla?|oklch|oklab|lab|lch|hwb|color)\(/;

describe("cssVariables", () => {
  const text = cssVariables();

  test("one :root rule with every token, in token order", () => {
    expect(text.startsWith(":root { --night: #090d18;")).toBe(true);
    expect(text.endsWith(" }")).toBe(true);
    for (const [name, value] of Object.entries(color)) expect(text).toContain(`--${name}: ${value};`);
    expect(text.indexOf("--type-1:")).toBeLessThan(text.indexOf("--type-10:"));
    expect(text.match(/--/g)).toHaveLength(Object.keys(color).length);
  });
});

describe("applyTheme", () => {
  afterEach(() => document.getElementById(THEME_STYLE_ID)?.remove());

  test("adds one style element first in head, and stays one when called again", () => {
    document.head.append(document.createElement("meta"));
    applyTheme(document);
    applyTheme(document);
    const styles = document.head.querySelectorAll(`#${THEME_STYLE_ID}`);
    expect(styles).toHaveLength(1);
    expect(document.head.firstElementChild?.id).toBe(THEME_STYLE_ID);
    expect(styles[0]?.textContent).toBe(cssVariables());
  });

  test("refreshes stale content", () => {
    const old = document.createElement("style");
    old.id = THEME_STYLE_ID;
    old.textContent = ":root { --night: stale; }";
    document.head.append(old);
    applyTheme(document);
    expect(document.getElementById(THEME_STYLE_ID)?.textContent).toBe(cssVariables());
  });
});

describe("styles.css", () => {
  test("uses no colour literal: every colour is var(--token)", () => {
    expect(code).not.toMatch(COLOUR_LITERAL);
  });

  test("every var() it uses is a token or a property the stylesheet declares itself", () => {
    const used = [...code.matchAll(/var\(--([a-z0-9-]+)\)/g)].map((m) => m[1]);
    const declared = [...code.matchAll(/--([a-z0-9-]+):/g)].map((m) => m[1] ?? "");
    const known = new Set([...Object.keys(color), ...declared]);
    expect(used.length).toBeGreaterThan(10);
    expect(used.filter((name) => !known.has(name ?? ""))).toEqual([]);
  });

  test("has the skip link, the chapter bar and the current chapter style", () => {
    expect(css).toContain(".skip:focus");
    expect(css).toContain('nav.chapters a[aria-current="page"]');
  });
});
