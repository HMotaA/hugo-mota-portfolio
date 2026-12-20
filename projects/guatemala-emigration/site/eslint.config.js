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
    // B-080: the coder left a file without a final newline and no check saw it (Python has ruff W292).
    rules: { ...reactHooks.configs.recommended.rules, "eol-last": ["error", "always"], "no-multiple-empty-lines": ["error", { max: 1, maxEOF: 0 }] },
  },
  {
    // Colours come only from src/tokens.ts, generated from site/design/DESIGN.md (SITE.md, ui-design §4).
    files: ["src/**/*.{ts,tsx}"],
    ignores: ["src/tokens.ts"],
    rules: {
      "no-restricted-syntax": [
        "error",
        {
          selector: "Literal[value=/#[0-9a-fA-F]{3,8}\\b|\\b(rgba?|hsla?|oklch|oklab|lab|lch)\\(/]",
          message: "Colour literal: use color or linear from src/tokens.ts (DESIGN.md).",
        },
        {
          selector: "TemplateElement[value.raw=/#[0-9a-fA-F]{3,8}\\b|\\b(rgba?|hsla?|oklch|oklab|lab|lch)\\(/]",
          message: "Colour literal: use color or linear from src/tokens.ts (DESIGN.md).",
        },
        {
          selector: "Literal[raw=/^0x[0-9a-fA-F]{6}$/]",
          message: "Hex colour number: use linear from src/tokens.ts (DESIGN.md).",
        },
      ],
    },
  },
);
