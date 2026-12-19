// After `vite build`: one index.html per chapter path (its own <title>, so a cold link and a shared preview card are
// right), a real 404.html, and noindex headers for previews. Static hosting (Cloudflare Pages) then needs no catch-all.
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";

const SITE = "Customer Behavior Lab";
const CHAPTERS = [
  ["/", "Who are the customers?"], ["/types", "Who says yes?"], ["/persona", "Why do they say no? AI personas answer"],
  ["/why", "Which channel reaches them?"], ["/try", "What would my offer do?"], ["/trust", "Did the algorithm hold up a year later?"],
  ["/built", "What's real, what's synthetic?"],
];
const html = readFileSync("dist/index.html", "utf8");
const titled = (title) => html.replace(/<title>[^<]*<\/title>/, `<title>${title.replace(/'/g, "&#39;")} · ${SITE}</title>`);
for (const [path, title] of CHAPTERS) {
  const dir = path === "/" ? "dist" : `dist${path}`;
  mkdirSync(dir, { recursive: true });
  writeFileSync(`${dir}/index.html`, titled(title));
}
writeFileSync("dist/404.html", titled("Page not found"));
writeFileSync("dist/_headers", "/*\n  X-Robots-Tag: noindex\n");
console.log(`postbuild: ${CHAPTERS.length} chapter pages, 404.html, _headers`);
