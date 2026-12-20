import { defineConfig, devices } from "@playwright/test";

// End-to-end checks on the built site served like Cloudflare Pages (static files, no catch-all). SVG only, no WebGL.
export default defineConfig({
  testDir: "e2e",
  timeout: 60_000,
  retries: 0,
  reporter: [["list"]],
  use: {
    baseURL: "http://127.0.0.1:4174",
    ...devices["Desktop Chrome"],
    colorScheme: "light",
    launchOptions: { executablePath: process.env.PW_CHROMIUM || undefined },
  },
  webServer: {
    command: "node scripts/serve-dist.mjs 4174",
    url: "http://127.0.0.1:4174/",
    reuseExistingServer: false,
  },
});
