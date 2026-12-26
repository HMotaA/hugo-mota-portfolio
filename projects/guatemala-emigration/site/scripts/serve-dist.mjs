// A static file server for dist/ that behaves like Cloudflare Pages without a catch-all: /path serves
// /path/index.html, a missing file serves 404.html with status 404, and text is Brotli-compressed when the browser
// accepts it (as Pages does), so Lighthouse sees real transfer sizes. Used by the end-to-end tests and Lighthouse.
import { createServer } from "node:http";
import { existsSync, readFileSync, statSync } from "node:fs";
import { extname, join, normalize } from "node:path";
import { brotliCompressSync } from "node:zlib";

const ROOT = "dist";
const TYPES = { ".html": "text/html", ".js": "text/javascript", ".css": "text/css", ".json": "application/json",
  ".woff2": "font/woff2", ".woff": "font/woff", ".svg": "image/svg+xml" };
const port = Number(process.argv[2] ?? 4173);
// Each file is compressed once and kept: compressing on every request (about 0.6 s of blocking work per page load)
// made parallel end-to-end tests wait past their 5 s limits (2026-12-20). dist/ does not change while serving.
const compressed = new Map();
const brotliOnce = (file, body) => {
  if (!compressed.has(file)) compressed.set(file, brotliCompressSync(body));
  return compressed.get(file);
};

createServer((req, res) => {
  let path;
  try {
    path = normalize(decodeURIComponent(new URL(req.url ?? "/", "http://x").pathname)).replace(/^(\.\.[/\\])+/, "");
  } catch { // an escape or address that can't be read ("/%"): the request is wrong, the server goes on
    res.writeHead(400, { "content-type": "text/plain" });
    res.end("Bad request");
    return;
  }
  let file = join(ROOT, path);
  if (existsSync(file) && statSync(file).isDirectory()) file = join(file, "index.html");
  const found = existsSync(file) && statSync(file).isFile();
  const body = readFileSync(found ? file : join(ROOT, "404.html"));
  const type = found ? (TYPES[extname(file)] ?? "application/octet-stream") : "text/html";
  const brotli = /\bbr\b/.test(String(req.headers["accept-encoding"] ?? "")) && !/woff2?$/.test(file);
  res.writeHead(found ? 200 : 404, { "content-type": type, ...(brotli ? { "content-encoding": "br" } : {}) });
  res.end(brotli ? brotliOnce(found ? file : "404.html", body) : body);
}).listen(port, "127.0.0.1");
