import { defineConfig, devices } from "@playwright/test";

// End-to-end checks on the built site served like Cloudflare Pages (static files, no catch-all).
// WebGL in CI has no GPU: SwiftShader draws it in software.
export default defineConfig({
  testDir: "e2e",
  timeout: 60_000,
  retries: 0,
  reporter: [["list"]],
  use: {
    baseURL: "http://127.0.0.1:4173",
    ...devices["Desktop Chrome"],
    launchOptions: {
      args: ["--enable-unsafe-swiftshader", "--use-angle=swiftshader", "--ignore-gpu-blocklist"],
      executablePath: process.env.PW_CHROMIUM || undefined,
    },
  },
  webServer: {
    command: "node scripts/serve-dist.mjs 4173",
    url: "http://127.0.0.1:4173/",
    reuseExistingServer: false,
  },
});
