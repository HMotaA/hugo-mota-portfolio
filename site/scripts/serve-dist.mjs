// A static file server for dist/ that behaves like Cloudflare Pages without a catch-all: /path serves
// /path/index.html, a missing file serves 404.html with status 404. Used by the end-to-end tests only.
import { createServer } from "node:http";
import { existsSync, readFileSync, statSync } from "node:fs";
import { extname, join, normalize } from "node:path";

const ROOT = "dist";
const TYPES = { ".html": "text/html", ".js": "text/javascript", ".css": "text/css", ".json": "application/json",
  ".woff2": "font/woff2", ".woff": "font/woff", ".svg": "image/svg+xml" };
const port = Number(process.argv[2] ?? 4173);

createServer((req, res) => {
  const path = normalize(decodeURIComponent(new URL(req.url ?? "/", "http://x").pathname)).replace(/^(\.\.[/\\])+/, "");
  let file = join(ROOT, path);
  if (existsSync(file) && statSync(file).isDirectory()) file = join(file, "index.html");
  const found = existsSync(file) && statSync(file).isFile();
  const body = readFileSync(found ? file : join(ROOT, "404.html"));
  const type = found ? (TYPES[extname(file)] ?? "application/octet-stream") : "text/html";
  res.writeHead(found ? 200 : 404, { "content-type": type });
  res.end(body);
}).listen(port, "127.0.0.1");
