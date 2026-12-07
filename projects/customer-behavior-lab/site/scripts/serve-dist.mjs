// A static file server for dist/ that behaves like Cloudflare Pages without a catch-all: /path redirects (308) to
// /path/ when /path is a folder, as Pages does, keeping the query; /path/ serves /path/index.html; a missing file
// serves 404.html with status 404; and text is Brotli-compressed when the browser accepts it (as Pages does), so
// Lighthouse sees real transfer sizes. Used by the end-to-end tests and Lighthouse. The redirect matters: without it,
// the tests missed that the live chapter bar marked no current chapter on /types/ to /built/ (M7 A1).
import { createServer } from "node:http";
import { existsSync, readFileSync, statSync } from "node:fs";
import { extname, join, normalize } from "node:path";
import { brotliCompressSync } from "node:zlib";

const ROOT = "dist";
const TYPES = { ".html": "text/html", ".js": "text/javascript", ".css": "text/css", ".json": "application/json",
  ".woff2": "font/woff2", ".woff": "font/woff", ".svg": "image/svg+xml" };
const port = Number(process.argv[2] ?? 4173);

createServer((req, res) => {
  const url = new URL(req.url ?? "/", "http://x");
  const path = normalize(decodeURIComponent(url.pathname)).replace(/^(\.\.[/\\])+/, "");
  let file = join(ROOT, path);
  if (path !== "/" && !url.pathname.endsWith("/") && existsSync(file) && statSync(file).isDirectory()) {
    res.writeHead(308, { location: `${url.pathname}/${url.search}` });
    res.end();
    return;
  }
  if (existsSync(file) && statSync(file).isDirectory()) file = join(file, "index.html");
  const found = existsSync(file) && statSync(file).isFile();
  const body = readFileSync(found ? file : join(ROOT, "404.html"));
  const type = found ? (TYPES[extname(file)] ?? "application/octet-stream") : "text/html";
  const brotli = /\bbr\b/.test(String(req.headers["accept-encoding"] ?? "")) && !/woff2?$/.test(file);
  res.writeHead(found ? 200 : 404, { "content-type": type, ...(brotli ? { "content-encoding": "br" } : {}) });
  res.end(brotli ? brotliCompressSync(body) : body);
}).listen(port, "127.0.0.1");
