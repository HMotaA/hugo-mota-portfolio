// Size budgets (M3 plan, section 6), measured on the built site with gzip level 9.
import { readdirSync, readFileSync } from "node:fs";
import { gzipSync } from "node:zlib";

const KB = 1024;
const gz = (file) => gzipSync(readFileSync(file), { level: 9 }).length;
const manifest = JSON.parse(readFileSync("dist/.vite/manifest.json", "utf8"));
const entry = Object.values(manifest).find((chunk) => chunk.isEntry);

/** The entry chunk and every chunk it imports statically (what loads before the galaxy). */
function firstLoad(chunk, seen = new Set()) {
  if (seen.has(chunk.file)) return 0;
  seen.add(chunk.file);
  return gz(`dist/${chunk.file}`) + (chunk.imports ?? []).reduce((sum, key) => sum + firstLoad(manifest[key], seen), 0);
}

const scene = Object.values(manifest).find((chunk) => chunk.src === "src/galaxy/scene.ts");
const data = readdirSync("public/data/v1").filter((f) => f.endsWith(".json")).reduce((s, f) => s + gz(`public/data/v1/${f}`), 0);
const budgets = [
  ["first load (entry + static imports)", firstLoad(entry), 200 * KB],
  ["three.js scene chunk", scene ? gz(`dist/${scene.file}`) : Infinity, 180 * KB],
  ["chapter 1-2 data", data, 600 * KB],
];
let failed = false;
for (const [name, size, limit] of budgets) {
  const ok = size <= limit;
  failed ||= !ok;
  console.log(`${ok ? "ok  " : "OVER"} ${name}: ${(size / KB).toFixed(1)} KB of ${limit / KB} KB`);
}
process.exit(failed ? 1 : 0);
