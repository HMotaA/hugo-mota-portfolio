import { defineConfig, devices } from "@playwright/test";

// End-to-end checks on the built site served like Cloudflare Pages (static files, no catch-all). SVG only, no WebGL.
// With SITE_URL they run against that web address instead, and no local server starts:
//   SITE_URL=https://guatemala-emigration.pages.dev npx playwright test
const SITE_URL = process.env.SITE_URL?.replace(/\/+$/, "") || undefined;
const LOCAL = "http://127.0.0.1:4174";

export default defineConfig({
  testDir: "e2e",
  timeout: 60_000,
  retries: 0,
  reporter: [["list"]],
  use: {
    baseURL: SITE_URL ?? LOCAL,
    ...devices["Desktop Chrome"],
    colorScheme: "light",
    launchOptions: { executablePath: process.env.PW_CHROMIUM || undefined },
  },
  webServer: SITE_URL
    ? undefined
    : { command: "node scripts/serve-dist.mjs 4174", url: `${LOCAL}/`, reuseExistingServer: false },
});
