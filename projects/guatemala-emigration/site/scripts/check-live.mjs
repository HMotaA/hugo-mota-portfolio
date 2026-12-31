// The site at a web address against the build in dist/: the same bytes in every file, each header of dist/_headers
// (one asks search engines not to list it), a real 404, and nothing of the build that a visitor should not get. With --links, also every link that
// leaves the page, with everything on it open. It reads only; it changes nothing.
//   cd site && npm run build && node scripts/check-live.mjs https://guatemala-emigration.pages.dev [--links]
// Exit 0 when all hold, 1 on any problem, 2 on a wrong call or no dist/.
import { existsSync, readdirSync, readFileSync, statSync } from "node:fs";
import { join } from "node:path";

const base = process.argv[2]?.replace(/\/+$/, "");
if (!/^https?:\/\/[^/]+$/.test(base ?? "") || !existsSync("dist/index.html")) {
  console.error("check-live: give the address with no path, and run `npm run build` first");
  process.exit(2);
}

const problems = [];
const get = (path) => fetch(base + path, { redirect: "manual", signal: AbortSignal.timeout(20_000) });
const files = readdirSync("dist", { recursive: true }).filter((f) => statSync(join("dist", f)).isFile() && f !== "_headers");
const headers = readFileSync("dist/_headers", "utf8").split("\n").filter((l) => /^\s+\S+:/.test(l))
  .map((l) => [l.slice(0, l.indexOf(":")).trim().toLowerCase(), l.slice(l.indexOf(":") + 1).trim()]);
if (!headers.some(([name, value]) => name === "x-robots-tag" && value === "noindex")) problems.push("dist/_headers has no noindex");
const PAGES = { "index.html": ["/", 200], "404.html": ["/no-such-page", 404] };

for (const file of files) {
  const [path, status] = PAGES[file] ?? [`/${file}`, 200];
  const res = await get(path);
  const body = Buffer.from(await res.arrayBuffer());
  if (res.status !== status) problems.push(`${path} answered ${res.status}, not ${status}`);
  else if (!body.equals(readFileSync(join("dist", file)))) problems.push(`${path} differs from dist/${file}`);
  for (const [name, value] of headers) if (res.headers.get(name) !== value) problems.push(`${path} has not the header ${name}: ${value}`);
}
for (const path of ["/_headers", "/.vite/manifest.json"]) {
  const { status } = await get(path);
  if (status !== 404) problems.push(`${path} answered ${status}, not 404`);
}

let links = [];
if (process.argv.includes("--links")) {
  const { chromium } = await import("@playwright/test");
  const browser = await chromium.launch({ executablePath: process.env.PW_CHROMIUM || undefined });
  const page = await browser.newPage();
  await page.goto(base);
  await page.locator(".desk-ticket").first().waitFor();
  await page.waitForFunction(() => document.querySelectorAll('[data-load]:not([data-load="ready"])').length === 0);
  // One at a time: opening an answer may close another.
  const seen = async () => links.push(...(await page.evaluate(() => [...document.links].map((a) => a.href.split("#")[0]))));
  await seen();
  for (const button of await page.locator("button[aria-expanded]").all()) {
    if ((await button.getAttribute("aria-expanded")) === "false") await button.click();
    await seen();
  }
  await browser.close();
  links = [...new Set(links)].filter((href) => !href.startsWith(base));
  for (const href of links) {
    const status = await fetch(href, { signal: AbortSignal.timeout(20_000) }).then((r) => r.status, (e) => String(e));
    if (status !== 200) problems.push(`link ${href} answered ${status}`);
  }
  if (links.length === 0) problems.push("no link leaves the page: the check saw none");
}

for (const p of problems) console.log(`FAIL  ${p}`);
console.log(`${problems.length ? "FAIL" : "PASS"}  ${files.length} files, ${links.length} links, ${problems.length} problem(s) at ${base}`);
process.exit(problems.length ? 1 : 0);
