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
// engine.json loads only with chapters 4 and 5 (M4 plan, section 4) and persona.json only with chapter 3 (M5 plan,
// section 4), so each has its own budget.
const LAZY_DATA = ["engine.json", "persona.json", "evidence.json"];
const data = readdirSync("public/data/v1")
  .filter((f) => f.endsWith(".json") && !LAZY_DATA.includes(f))
  .reduce((s, f) => s + gz(`public/data/v1/${f}`), 0);
const firstLoadFiles = new Set();
const budgets = [
  ["first load (entry + static imports)", firstLoad(entry, firstLoadFiles), 200 * KB],
  ["three.js scene chunk", scene ? gz(`dist/${scene.file}`) : Infinity, 180 * KB],
  ["chapter 1-2 data", data, 600 * KB],
  ["engine data (chapters 4-5)", gz("public/data/v1/engine.json"), 60 * KB],
  ["persona data (chapter 3)", gz("public/data/v1/persona.json"), 40 * KB],
  ["evidence data (chapter 6)", gz("public/data/v1/evidence.json"), 10 * KB],
];
let failed = false;
// Lazy code (M4 plan, section 6): these modules must have their own chunks, outside the first load.
for (const src of ["src/chapters/Persona.tsx", "src/chapters/Why.tsx", "src/chapters/Try.tsx", "src/chapters/Trust.tsx", "src/chapters/Built.tsx"]) {
  const chunk = Object.values(manifest).find((c) => c.src === src);
  const lazy = chunk !== undefined && !firstLoadFiles.has(chunk.file);
  failed ||= !lazy;
  console.log(`${lazy ? "ok  " : "FAIL"} ${src} ${lazy ? "loads lazily" : "is missing or in the first load"}`);
}
// Lazy data is fetched only from lazy code: no first-load file may name engine.json or persona.json.
for (const name of LAZY_DATA) {
  const eager = [...firstLoadFiles].filter((file) => readFileSync(`dist/${file}`, "utf8").includes(name));
  failed ||= eager.length > 0;
  console.log(`${eager.length ? "FAIL" : "ok  "} ${name} named in the first load: ${eager.join(", ") || "nowhere"}`);
}
for (const [name, size, limit] of budgets) {
  const ok = size <= limit;
  failed ||= !ok;
  console.log(`${ok ? "ok  " : "OVER"} ${name}: ${(size / KB).toFixed(1)} KB of ${limit / KB} KB`);
}
process.exit(failed ? 1 : 0);
