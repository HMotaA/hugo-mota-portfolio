// After `vite build`: a real 404.html and the headers of every answer (one asks search engines not to list the site), so static hosting (Cloudflare Pages) needs no
// catch-all. The site is one scrolling page (docs/ui-plan.md); chapter pages are added here when they exist.
import { readdirSync, readFileSync, writeFileSync } from "node:fs";

// All of dist/ goes online, so a hidden file or folder (a tool's own, like .vite/) stops the build.
const hidden = readdirSync("dist", { recursive: true }).filter((f) => f.split(/[/\\]/).at(-1).startsWith("."));
if (hidden.length > 0) throw new Error(`postbuild: hidden files in dist/: ${hidden.join(", ")}`);

// The 404 page is the build's own page with other words and without its script: with it, a wrong address showed the whole
// study under the title "Page not found" (2026-12-30).
const swap = (html, what, pattern, words) => {
  if (!pattern.test(html)) throw new Error(`postbuild: dist/index.html has no ${what} to replace`);
  return html.replace(pattern, words);
};
let missing = readFileSync("dist/index.html", "utf8");
missing = swap(missing, "<title>", /<title>[^<]*<\/title>/, "<title>Page not found · Guatemala emigration</title>");
missing = swap(missing, "#root", /<div id="root">[\s\S]*<\/div>(?=\s*<\/body>)/, `<main id="content" class="plain-page">
      <h1>Page not found</h1>
      <p>There is no page at this address. The study is at <a href="/">Guatemala emigration, 2008 to 2018</a>.</p>
    </main>`);
missing = missing.replace(/\s*<script type="module"[^>]*><\/script>|\s*<link rel="modulepreload"[^>]*>/g, "");
if (missing.includes("<script")) throw new Error("postbuild: the 404 page still has a script");
writeFileSync("dist/404.html", missing);

// What Cloudflare Pages sends with every answer. The page loads only its own files and is shown in no other page's frame,
// so everything else is closed; e2e/headers.spec.ts drives the whole site under these exact lines.
const POLICY = ["default-src 'none'", ...["script", "style", "font", "connect", "img"].map((what) => `${what}-src 'self'`),
  "base-uri 'none'", "form-action 'none'", "frame-ancestors 'none'"].join("; ");
const HEADERS = {
  "X-Robots-Tag": "noindex",
  "Content-Security-Policy": POLICY,
  "X-Content-Type-Options": "nosniff",
  "Referrer-Policy": "strict-origin-when-cross-origin",
};
writeFileSync("dist/_headers", ["/*", ...Object.entries(HEADERS).map(([name, value]) => `  ${name}: ${value}`), ""].join("\n"));
console.log("postbuild: 404.html, _headers");
