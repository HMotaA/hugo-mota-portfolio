// Lighthouse gate (ui-audit skill, section 3): every route, phone (Lighthouse's default mobile emulation and throttling)
// and desktop, on the built site served like Cloudflare Pages (Brotli). Each score is the median of RUNS runs, because a
// single run's performance score varies by several points. Fails below accessibility 95, performance 90 or best
// practices 95. Writes audit/lighthouse.json. Chrome: CHROME_PATH, else Playwright's Chromium.
import { spawn, execFileSync } from "node:child_process";
import { mkdtempSync, readFileSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { chromium } from "@playwright/test";

const ROUTES = ["/", "/types", "/persona", "/why?type=9", "/try?type=9&seed=42", "/trust", "/built"];
const MIN = { accessibility: 95, performance: 90, "best-practices": 95 };
const PORT = 4183;
const RUNS = Number(process.env.LIGHTHOUSE_RUNS ?? 3);
const median = (v) => [...v].sort((a, b) => a - b)[Math.floor(v.length / 2)];
const chrome = process.env.CHROME_PATH || chromium.executablePath();

const server = spawn(process.execPath, ["scripts/serve-dist.mjs", String(PORT)], { stdio: "ignore" });
await new Promise((resolve) => setTimeout(resolve, 800));
const dir = mkdtempSync(join(tmpdir(), "lighthouse-"));
const results = [];
let failed = false;
try {
  for (const form of ["mobile", "desktop"]) {
    for (const route of ROUTES) {
      const runs = [];
      let failing = [];
      for (let k = 0; k < RUNS; k++) {
        const out = join(dir, `report-${k}.json`);
        const args = [
          `http://127.0.0.1:${PORT}${route}`, "--output=json", `--output-path=${out}`, "--quiet",
          "--only-categories=performance,accessibility,best-practices",
          "--chrome-flags=--headless=new --no-sandbox",
          ...(form === "desktop" ? ["--preset=desktop"] : []),
        ];
        execFileSync(join("node_modules", ".bin", "lighthouse"), args, { env: { ...process.env, CHROME_PATH: chrome }, stdio: "ignore" });
        const report = JSON.parse(readFileSync(out, "utf8"));
        runs.push(Object.fromEntries(Object.keys(MIN).map((c) => [c, Math.round(100 * (report.categories[c]?.score ?? 0))])));
        failing = Object.values(report.audits)
          .filter((a) => a.score !== null && a.score < 0.9 && a.scoreDisplayMode !== "informative" && a.scoreDisplayMode !== "notApplicable")
          .map((a) => `${a.id} (${a.displayValue ?? a.score})`);
      }
      const scores = Object.fromEntries(Object.keys(MIN).map((c) => [c, median(runs.map((r) => r[c]))]));
      const low = Object.entries(MIN).filter(([k, min]) => (scores[k] ?? 0) < min).map(([k]) => k);
      failed ||= low.length > 0;
      results.push({ form, route, scores, runs: runs.map((r) => r.performance), below: low, weak_audits: failing });
      console.log(`${low.length ? "FAIL" : "ok  "} ${form.padEnd(7)} ${route.padEnd(22)} ${JSON.stringify(scores)} perf runs ${runs.map((r) => r.performance).join("/")}${low.length ? "  weak: " + failing.join(", ") : ""}`);
    }
  }
} finally {
  server.kill();
}
writeFileSync("audit/lighthouse.json", JSON.stringify({ lighthouse: "13.6.0", runs: RUNS, minimums: MIN, results }, null, 1) + "\n");
process.exit(failed ? 1 : 0);
