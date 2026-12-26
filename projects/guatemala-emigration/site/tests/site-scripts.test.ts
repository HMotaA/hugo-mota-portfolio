// @vitest-environment node
// The build and audit scripts (site/scripts, site/audit): each stops or reports when it has nothing real to check.
import { spawn, spawnSync } from "node:child_process";
import { chmodSync, copyFileSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { createServer, type AddressInfo, type Server } from "node:net";
import { createServer as createHttp } from "node:http";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";
import { pathToFileURL } from "node:url";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

let folder: string;
beforeEach(() => {
  folder = mkdtempSync(join(tmpdir(), "site-scripts-"));
  mkdirSync(join(folder, "dist"));
});
afterEach(() => {
  vi.unstubAllGlobals();
  rmSync(folder, { recursive: true });
});

const listen = (s: Server) =>
  new Promise<number>((done) => s.listen(0, "127.0.0.1", () => done((s.address() as AddressInfo).port)));

/** Runs a site script in the temporary folder. */
const run = (script: string, env: Record<string, string> = {}) =>
  spawnSync(process.execPath, [resolve(process.cwd(), script)], {
    cwd: folder,
    encoding: "utf8",
    env: { ...process.env, ...env },
    timeout: 20_000,
  });

describe("postbuild.mjs", () => {
  it("retitles the 404 page, and fails when there is no title to replace", () => {
    writeFileSync(join(folder, "dist/index.html"), "<title>Home</title>");
    expect(run("scripts/postbuild.mjs").status).toBe(0);
    expect(readFileSync(join(folder, "dist/404.html"), "utf8")).toBe(
      "<title>Page not found · Guatemala emigration</title>",
    );
    writeFileSync(join(folder, "dist/index.html"), "<p>no title</p>");
    const bad = run("scripts/postbuild.mjs");
    expect(bad.status).not.toBe(0);
    expect(bad.stderr).toContain("has no <title>");
  });
});

describe("lighthouse.mjs", () => {
  /** A fake lighthouse that exits 0 and writes `report`. */
  function fake(report: object) {
    writeFileSync(join(folder, "dist/index.html"), "home");
    mkdirSync(join(folder, "scripts"));
    copyFileSync(resolve(process.cwd(), "scripts/serve-dist.mjs"), join(folder, "scripts/serve-dist.mjs"));
    mkdirSync(join(folder, "node_modules/.bin"), { recursive: true });
    const bin = join(folder, "node_modules/.bin/lighthouse");
    writeFileSync(
      bin,
      `#!/usr/bin/env node\nconst p = process.argv.find((a) => a.startsWith("--output-path=")).slice(14);\n` +
        `require("node:fs").writeFileSync(p, ${JSON.stringify(JSON.stringify(report))});\n`,
    );
    chmodSync(bin, 0o755);
  }
  const REPORT = { categories: {}, audits: { "cumulative-layout-shift": { numericValue: 0 } } };

  it("fails when a report says the page did not load, and passes when it did", async () => {
    const s = createServer();
    const port = await listen(s);
    await new Promise((r) => s.close(r));
    const env = { LH_PORT: String(port), CHROME_PATH: "/none" };
    fake(REPORT);
    expect(run("scripts/lighthouse.mjs", env).status).toBe(0);
    rmSync(join(folder, "node_modules"), { recursive: true });
    rmSync(join(folder, "scripts"), { recursive: true });
    fake({ ...REPORT, runtimeError: { code: "NO_FCP" } });
    const bad = run("scripts/lighthouse.mjs", env);
    expect(bad.stdout).toContain("runtime error NO_FCP");
    expect(bad.status).toBe(1);
  }, 30_000);

  it("stops when another server already holds the port", () => {
    fake(REPORT);
    // The other server runs in its own process: spawnSync blocks this one.
    const other = spawn(process.execPath, [
      "-e",
      'const s = require("node:http").createServer((q, r) => r.end("other")).listen(0, "127.0.0.1", () => console.log(s.address().port));',
    ]);
    return new Promise<void>((done, fail) => {
      other.stdout.once("data", (d: Buffer) => {
        const r = run("scripts/lighthouse.mjs", { LH_PORT: String(d).trim(), CHROME_PATH: "/none" });
        other.kill();
        try {
          expect(r.stderr).toContain("another server already answers");
          expect(r.status).toBe(1);
          done();
        } catch (e) {
          fail(e as Error);
        }
      });
    });
  }, 30_000);
});

describe("content_check.mjs", () => {
  const load = async () =>
    (await import(/* @vite-ignore */ pathToFileURL(resolve(process.cwd(), "audit/content_check.mjs")).href)) as {
      setup: (base: string) => Promise<unknown>;
      check: (a: { page: object; data: unknown }) => Promise<string[]>;
    };

  it("stops when a data file does not answer 200", async () => {
    const server = createHttp((_, res) => {
      res.statusCode = 404;
      res.end("{}");
    });
    const port = await listen(server as unknown as Server);
    try {
      await expect((await load()).setup(`http://127.0.0.1:${port}`)).rejects.toThrow("data/tablero.json answered 404");
    } finally {
      server.close();
    }
  });

  it("reports a board that never shows its rows", async () => {
    const { setup, check } = await load();
    vi.stubGlobal("fetch", (url: string) =>
      Promise.resolve(new Response(readFileSync(resolve(process.cwd(), "public/data", url.split("/").at(-1) ?? "")))),
    );
    const data = await setup("");
    const body = "These are municipal patterns, not facts about any person or household. ".repeat(3);
    const page = {
      waitForSelector: () => Promise.reject(new Error("timeout")),
      evaluate: () => Promise.resolve({ body, board: [], figures: null, expanded: [], panels: [] }),
    };
    expect(await check({ page, data })).toEqual([
      "the board shows 0 rows, the data has 22",
      "the national rate under the board is missing or differs from the data",
    ]);
  });
});
