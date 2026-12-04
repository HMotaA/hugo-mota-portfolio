/** Puts the design tokens on the page as CSS custom properties (--night, --type-1, ...), so stylesheets use var()
 * and never a colour literal. The values come only from tokens.ts, generated from design/DESIGN.md. */
import { color } from "./tokens";

export const THEME_STYLE_ID = "design-tokens";

/** One :root rule with a custom property per token, in token order. */
export function cssVariables(): string {
  const declarations = Object.entries(color).map(([name, value]) => `--${name}: ${value};`);
  return `:root { ${declarations.join(" ")} }`;
}

/** Adds (or refreshes) the token style element in doc's head; calling it twice leaves one element. */
export function applyTheme(doc: Document): void {
  let style = doc.getElementById(THEME_STYLE_ID);
  if (!style) {
    style = doc.createElement("style");
    style.id = THEME_STYLE_ID;
    doc.head.prepend(style);
  }
  (style as HTMLStyleElement).textContent = cssVariables();
}
