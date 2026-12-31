// Lighthouse on the built site, as the UI audit runs it (ui-audit section 7): dist/ served by serve-dist.mjs (Brotli,
// like Cloudflare Pages), three runs of the default mobile profile with simulated throttling, JSON reports written to
// audit/lh/home-1.json to home-3.json. Budgets are judged by the studio's lighthouse_check.py on the median of the
// three; this script only runs Lighthouse and prints each run.
//   npm --prefix site run build && npm --prefix site run lighthouse
//   python3 <studio>/skills/ui-audit/scripts/lighthouse_check.py site/audit/lh/home-*.json --min-runs 3
// With SITE_URL it measures that web address instead, over the real network, and starts no server.
// Chrome: CHROME_PATH if set, else Playwright's Chromium. Port: LH_PORT if set, else 4199. Exit 0 when three reports
// were written, 1 when a run failed or another server holds the port, 2 when dist/ is missing.
import { spawn, spawnSync } from "node:child_process";
import { existsSync, mkdirSync, readFileSync, rmSync } from "node:fs";
import { createRequire } from "node:module";
import { join } from "node:path";

const RUNS = 3;
const PORT = Number(process.env.LH_PORT ?? 4199);
const OUT = "audit/lh";
const LIVE = process.env.SITE_URL;
const URL = LIVE ? `${LIVE.replace(/\/+$/, "")}/` : `http://127.0.0.1:${PORT}/`;

if (!LIVE && !existsSync("dist/index.html")) {
  console.error("lighthouse: dist/index.html is missing; run `npm run build` first");
  process.exit(2);
}

if (!LIVE && await fetch(URL).then(() => true, () => false)) {
  console.error(`lighthouse: another server already answers on ${URL}; stop it, or it would be measured instead of dist/`);
  process.exit(1);
}

const require = createRequire(import.meta.url);
const chrome = process.env.CHROME_PATH ?? require("@playwright/test").chromium.executablePath();
const server = LIVE ? null : spawn(process.execPath, ["scripts/serve-dist.mjs", String(PORT)], { stdio: "ignore" });

/** Waits until the server answers, for at most 5 s. */
async function ready() {
  for (let i = 0; i < 50; i += 1) {
    try {
      if ((await fetch(URL)).ok) return;
    } catch {
      // not listening yet
    }
    await new Promise((r) => setTimeout(r, 100));
  }
  throw new Error(`lighthouse: no site answered on ${URL}`);
}

let failed = false;
try {
  await ready();
  mkdirSync(OUT, { recursive: true });
  for (let run = 1; run <= RUNS; run += 1) {
    const path = join(OUT, `home-${run}.json`);
    rmSync(path, { force: true }); // an earlier report must not stand in for this run
    const r = spawnSync(
      join("node_modules", ".bin", "lighthouse"),
      [URL, "--only-categories=performance,accessibility,best-practices", "--output=json", `--output-path=${path}`,
        "--quiet", "--chrome-flags=--headless=new --no-sandbox"],
      { env: { ...process.env, CHROME_PATH: chrome }, stdio: ["ignore", "ignore", "inherit"] },
    );
    if (r.status !== 0 || !existsSync(path)) {
      console.error(`lighthouse: run ${run} failed (exit ${r.status})`);
      failed = true;
      continue;
    }
    const lh = JSON.parse(readFileSync(path, "utf8"));
    // Lighthouse can exit 0 with a report that says the page never loaded.
    if (lh.runtimeError) failed = true;
    const score = (k) => Math.round((lh.categories[k]?.score ?? 0) * 100);
    const audit = (k) => lh.audits[k]?.numericValue ?? NaN;
    console.log(
      `run ${run}: performance ${score("performance")}, accessibility ${score("accessibility")}, ` +
        `best practices ${score("best-practices")}, LCP ${Math.round(audit("largest-contentful-paint"))} ms, ` +
        `CLS ${audit("cumulative-layout-shift").toFixed(3)}, TBT ${Math.round(audit("total-blocking-time"))} ms` +
        (lh.runtimeError ? `, runtime error ${lh.runtimeError.code}` : ""),
    );
  }
} finally {
  server?.kill();
}
process.exit(failed ? 1 : 0);
