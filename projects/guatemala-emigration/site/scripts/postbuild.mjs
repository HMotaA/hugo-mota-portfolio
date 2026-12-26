// After `vite build`: a real 404.html and noindex headers for previews, so static hosting (Cloudflare Pages) needs no
// catch-all. The site is one scrolling page (docs/ui-plan.md); chapter pages are added here when they exist.
import { readFileSync, writeFileSync } from "node:fs";

const SITE = "Guatemala emigration";
const html = readFileSync("dist/index.html", "utf8");
if (!/<title>[^<]*<\/title>/.test(html)) throw new Error("postbuild: dist/index.html has no <title> to replace");
const titled = (title) => html.replace(/<title>[^<]*<\/title>/, `<title>${title} · ${SITE}</title>`);
writeFileSync("dist/404.html", titled("Page not found"));
writeFileSync("dist/_headers", "/*\n  X-Robots-Tag: noindex\n");
console.log("postbuild: 404.html, _headers");
