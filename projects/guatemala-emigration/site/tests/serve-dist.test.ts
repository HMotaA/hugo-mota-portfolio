// @vitest-environment node
// The static server behind the end-to-end tests: a request it cannot read costs that request, not the server.
import { type ChildProcess, spawn } from "node:child_process";
import { mkdirSync, mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { createServer, type AddressInfo } from "node:net";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";
import { afterAll, beforeAll, expect, it, vi } from "vitest";

let server: ChildProcess;
let folder: string;
let base: string;

const freePort = () =>
  new Promise<number>((done) => {
    const s = createServer().listen(0, "127.0.0.1", () => {
      const { port } = s.address() as AddressInfo;
      s.close(() => done(port));
    });
  });

beforeAll(async () => {
  folder = mkdtempSync(join(tmpdir(), "serve-dist-"));
  mkdirSync(join(folder, "dist"));
  writeFileSync(join(folder, "dist", "index.html"), "home");
  writeFileSync(join(folder, "dist", "404.html"), "missing");
  const port = await freePort();
  base = `http://127.0.0.1:${port}`;
  server = spawn(process.execPath, [resolve(process.cwd(), "scripts/serve-dist.mjs"), String(port)], { cwd: folder });
  await vi.waitFor(() => fetch(base), { timeout: 8000, interval: 50 });
}, 10_000);

afterAll(() => {
  server.kill();
  rmSync(folder, { recursive: true });
});

it.each(["/%", "/%zz", "/%c3"])("answers 400 to %s and goes on serving", async (path) => {
  expect((await fetch(base + path)).status).toBe(400);
  expect(await (await fetch(base)).text()).toBe("home");
  expect((await fetch(`${base}/none`)).status).toBe(404);
});
