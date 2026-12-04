# Brief B-021: the site scaffold (exact-code brief)

## Goal
Create the seven files below inside `site/`, **exactly** as given (same content, byte for byte apart from a final
newline). They are the specification. Then run the checks. **Do not edit any other file**, and never edit
`site/tests/`, `site/package.json` or `site/package-lock.json`.

## Files to read (only these)
- `site/tests/app.test.tsx`
- `site/package.json` (read only: it already has the scripts and the pinned packages)
- **Do not open any other file.** Don't `cd`. Don't run `npm install`: the packages are already installed.

## Context
The production site for the Customer Behavior Lab: Vite + React + TypeScript (strict), tested with vitest, linted
with eslint. This brief only sets up the skeleton: the page shows its title. Routing and chapters come later.

## The files

### `site/tsconfig.json`
```json
{
  "compilerOptions": {
    "target": "ES2023",
    "lib": ["ES2023", "DOM", "DOM.Iterable"],
    "module": "ESNext",
    "moduleResolution": "bundler",
    "jsx": "react-jsx",
    "strict": true,
    "noUncheckedIndexedAccess": true,
    "noUnusedLocals": true,
    "noUnusedParameters": true,
    "noFallthroughCasesInSwitch": true,
    "isolatedModules": true,
    "verbatimModuleSyntax": true,
    "resolveJsonModule": true,
    "skipLibCheck": true,
    "noEmit": true,
    "types": ["vite/client"]
  },
  "include": ["src", "tests", "vite.config.ts", "vitest.config.ts", "eslint.config.js"]
}
```

### `site/vite.config.ts`
```ts
import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

// Static site: no server. The manifest lets CI measure the entry chunk (M3 plan, section 6).
export default defineConfig({
  plugins: [react()],
  build: { target: "es2023", manifest: true, sourcemap: false },
});
```

### `site/vitest.config.ts`
```ts
import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";

export default defineConfig({
  plugins: [react()],
  test: { environment: "jsdom", include: ["tests/**/*.test.{ts,tsx}"] },
});
```

### `site/eslint.config.js`
```js
import js from "@eslint/js";
import reactHooks from "eslint-plugin-react-hooks";
import globals from "globals";
import tseslint from "typescript-eslint";

export default tseslint.config(
  { ignores: ["dist", "node_modules", "playwright-report", "test-results"] },
  {
    files: ["**/*.{ts,tsx}"],
    extends: [js.configs.recommended, ...tseslint.configs.strict],
    languageOptions: { ecmaVersion: 2023, globals: globals.browser },
    plugins: { "react-hooks": reactHooks },
    rules: { ...reactHooks.configs.recommended.rules },
  },
);
```

### `site/index.html`
```html
<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover" />
    <meta name="robots" content="noindex" />
    <title>Customer Behavior Lab</title>
  </head>
  <body>
    <div id="root"></div>
    <script type="module" src="/src/main.tsx"></script>
  </body>
</html>
```

### `site/src/App.tsx`
```tsx
/** The app root. B-021 renders the title only; routing and chapters arrive in B-023b. */
export function App() {
  return (
    <main id="main">
      <h1>Customer Behavior Lab</h1>
    </main>
  );
}
```

### `site/src/main.tsx`
```tsx
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { App } from "./App";

const root = document.getElementById("root");
if (!root) throw new Error("index.html has no #root element");
createRoot(root).render(
  <StrictMode>
    <App />
  </StrictMode>,
);
```

## How to work
- Create each file with the write tool, one at a time, copying the content exactly.
- Run commands from the current folder; don't `cd`. Use `npm --prefix site run <script>`.

## Rules
- Run `npm --prefix site run typecheck`, `npm --prefix site run lint`, `npm --prefix site run test` and
  `npm --prefix site run build`. All four must pass.
- If one fails, fix it with a small targeted edit **only if the file differs from this brief**; otherwise stop and
  report the error in one line. Never change the given content to make a check pass.
- Delete nothing. Leave `site/dist/` (the build output) in place; it is ignored by git.
