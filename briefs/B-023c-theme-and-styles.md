# Brief B-023c: the design system on the page (theme spec brief + exact styles)

## Goal
1. Create `site/src/theme.ts` with the two functions below (spec).
2. Create `site/src/styles.css` exactly as given.
3. Replace the content of `site/src/main.tsx` exactly as given.

The tests in `site/tests/theme.test.ts` must pass, and the existing tests must keep passing. **Do not edit any test**,
and never edit `site/src/tokens.ts` (it is generated).

## Files to read (only these)
- `site/tests/theme.test.ts`
- `site/src/main.tsx` (you replace it)
- **Do not open any other file.** `site/src/tokens.ts` exports `color`, an object `{ "night": "#090d18", ... }` from
  token name to CSS colour, in a fixed order. Don't `cd`. Don't run `npm install`.

## Context
The site may use colours only from the generated `tokens.ts`. So the page gets every token as a CSS custom property
(`--night`, `--type-1`, ...) from a small style element, and stylesheets only use `var(--token)`. A test fails on any
colour literal in the stylesheet.

## 1. `site/src/theme.ts` (spec; write exactly these exports, with no extra conditions)
```ts
/** Puts the design tokens on the page as CSS custom properties (--night, --type-1, ...), so stylesheets use var()
 * and never a colour literal. The values come only from tokens.ts, generated from design/DESIGN.md. */
import { color } from "./tokens";

export const THEME_STYLE_ID = "design-tokens";

/** One :root rule with a custom property per token, in token order. */
export function cssVariables(): string
//   declarations = Object.entries(color).map(([name, value]) => `--${name}: ${value};`)
//   return `:root { ${declarations.join(" ")} }`         e.g. ":root { --night: #090d18; --night-2: #101524; ... }"

/** Adds (or refreshes) the token style element in doc's head; calling it twice leaves one element. */
export function applyTheme(doc: Document): void
//   style = doc.getElementById(THEME_STYLE_ID)
//   if there is none: style = doc.createElement("style"); style.id = THEME_STYLE_ID; doc.head.prepend(style)
//   style.textContent = cssVariables()
```

## 2. `site/src/styles.css` (copy exactly)
```css
/* Base styles for the site: the night-first system of design/DESIGN.md. Colours only through var(--token): the
   tokens are set by src/theme.ts from tokens.ts. Fonts are self-hosted (@fontsource, imported in main.tsx). */
:root {
  --font-display: "Epilogue", system-ui, sans-serif;
  --font-body: "Inter", system-ui, sans-serif;
  --font-data: "IBM Plex Mono", ui-monospace, Menlo, monospace;
  color-scheme: dark;
}
* { box-sizing: border-box }
html { scroll-behavior: smooth; scroll-padding-top: calc(52px + env(safe-area-inset-top, 0px)) }
@media (prefers-reduced-motion: reduce) { html { scroll-behavior: auto } }
body { background: var(--night); color: var(--star); font-family: var(--font-body); margin: 0; line-height: 1.55 }
body::before { content: ""; position: fixed; inset: 0 0 auto; height: env(safe-area-inset-top, 0px); z-index: 10; background: var(--night) }
:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px }
.wrap { max-width: 1080px; margin: 0 auto; padding-left: max(16px, env(safe-area-inset-left, 0px)); padding-right: max(16px, env(safe-area-inset-right, 0px)) }

.skip { position: absolute; left: -9999px; top: 8px; z-index: 20; background: var(--accent); color: var(--night); padding: 8px 12px; border-radius: 999px; font: 600 13px var(--font-body); text-decoration: none }
.skip:focus { left: max(16px, env(safe-area-inset-left, 0px)) }

nav.chapters { position: sticky; top: env(safe-area-inset-top, 0px); z-index: 5; background: var(--veil); backdrop-filter: blur(8px); border-bottom: 1px solid var(--rule) }
nav.chapters .wrap { display: flex; gap: 4px; align-items: center; height: 48px; overflow-x: auto; scrollbar-width: none }
nav.chapters a { font: 500 12px var(--font-data); color: var(--dust); text-decoration: none; padding: 6px 10px; border-radius: 999px; white-space: nowrap }
nav.chapters a b { color: var(--faint); font-weight: 500; margin-right: 4px }
nav.chapters a[aria-current="page"] { color: var(--night); background: var(--accent) }
nav.chapters a[aria-current="page"] b { color: var(--night) }
nav.chapters .brand { font: 800 14px var(--font-display); letter-spacing: -0.01em; color: var(--star); margin-right: 10px; white-space: nowrap; background: none; padding: 0 }

section.ch { padding-block: 72px 24px }
.eyebrow { font: 500 12px var(--font-data); letter-spacing: 0.08em; text-transform: uppercase; color: var(--dust) }
h1, h2 { font-family: var(--font-display); font-weight: 800; letter-spacing: -0.035em; text-wrap: balance; margin: 10px 0 12px }
h1 { font-size: clamp(2rem, 5.4vw, 3.8rem); line-height: 0.98; max-width: 13ch }
h2 { font-size: clamp(1.7rem, 4vw, 2.8rem); line-height: 1.02; max-width: 20ch }
.lede { font-size: clamp(1rem, 1.7vw, 1.15rem); color: var(--dust); max-width: 62ch; margin: 0 0 28px }
.lede b { color: var(--star); font-weight: 600 }
.chip { display: inline-flex; align-items: center; gap: 6px; font: 500 12px var(--font-data); color: var(--dust); border: 1px solid var(--rule); border-radius: 999px; padding: 3px 10px }
```

## 3. `site/src/main.tsx` (replace the whole file with exactly this)
```tsx
import "@fontsource/epilogue/latin-800.css";
import "@fontsource/inter/latin-400.css";
import "@fontsource/inter/latin-500.css";
import "@fontsource/inter/latin-600.css";
import "@fontsource/ibm-plex-mono/latin-500.css";
import "@fontsource/ibm-plex-mono/latin-600.css";
import "./styles.css";
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { App } from "./App";
import { applyTheme } from "./theme";

applyTheme(document);
const root = document.getElementById("root");
if (!root) throw new Error("index.html has no #root element");
createRoot(root).render(
  <StrictMode>
    <App />
  </StrictMode>,
);
```

## How to work
- Write the three files with the write tool; run commands from the current folder; don't `cd`.
- If a check fails, fix only `theme.ts` with small targeted edits; never change the given CSS or main.tsx.

## Rules
- Only these three files. No new dependencies. No `console` calls.
- These must pass: `npm --prefix site run typecheck`, `npm --prefix site run lint`, `npm --prefix site run test`,
  `npm --prefix site run build`.
