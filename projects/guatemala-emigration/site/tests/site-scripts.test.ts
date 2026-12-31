// @vitest-environment node
// The build and audit scripts (site/scripts, site/audit): each stops or reports when it has nothing real to check.
import { spawn, spawnSync } from "node:child_process";
import { chmodSync, copyFileSync, cpSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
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
  const HOME =
    '<html><head><title>Home</title><script type="module" crossorigin src="/assets/a.js"></script>' +
    '<link rel="stylesheet" href="/assets/a.css"></head><body><div id="root"><main><p>Wait</p></main></div></body></html>';

  it("writes a 404 page that says so, with the site's styles and without its script", () => {
    writeFileSync(join(folder, "dist/index.html"), HOME);
    expect(run("scripts/postbuild.mjs").status).toBe(0);
    const page = readFileSync(join(folder, "dist/404.html"), "utf8");
    expect(page).toContain("<title>Page not found · Guatemala emigration</title>");
    expect(page).toContain("<h1>Page not found</h1>");
    expect(page).toContain('<link rel="stylesheet" href="/assets/a.css">');
    expect(page).toContain('<a href="/">Guatemala emigration, 2008 to 2018</a>');
    expect(page).not.toMatch(/<script|Wait/);
  });

  it.each([
    ["no title to replace", HOME.replace(/<title>.*<\/title>/, ""), "has no <title>"],
    ["no place for the page's words", HOME.replace('id="root"', 'id="app"'), "has no #root"],
    ["a script that it does not know", HOME.replace(' type="module"', ""), "still has a script"],
  ])("fails when there is %s", (_, html, said) => {
    writeFileSync(join(folder, "dist/index.html"), html);
    const bad = run("scripts/postbuild.mjs");
    expect(bad.status).not.toBe(0);
    expect(bad.stderr).toContain(said);
  });

  it("stops at a hidden file, which would go online with the rest", () => {
    writeFileSync(join(folder, "dist/index.html"), "<title>Home</title>");
    mkdirSync(join(folder, "dist/.vite"));
    writeFileSync(join(folder, "dist/.vite/manifest.json"), "{}");
    const bad = run("scripts/postbuild.mjs");
    expect(bad.status).not.toBe(0);
    expect(bad.stderr).toContain("hidden files in dist/: .vite");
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

  it("measures a web address when given one, with no server of its own", () => {
    fake(REPORT);
    rmSync(join(folder, "scripts"), { recursive: true });
    rmSync(join(folder, "dist/index.html"));
    const site = createHttp((_, res) => res.end("live"));
    return new Promise<void>((done, fail) => {
      site.listen(0, "127.0.0.1", () => {
        const url = `http://127.0.0.1:${(site.address() as AddressInfo).port}`;
        const lh = spawn(process.execPath, [resolve(process.cwd(), "scripts/lighthouse.mjs")], {
          cwd: folder,
          env: { ...process.env, SITE_URL: url, CHROME_PATH: "/none" },
        });
        lh.on("close", (code) => {
          site.close();
          if (code === 0) done();
          else fail(new Error(`exit ${code}`));
        });
      });
    });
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

describe("check-live.mjs", () => {
  /** Serves a copy of the build with one thing changed, in a process of its own, and checks it against dist/. */
  async function check(change: () => void): Promise<{ status: number | null; stdout: string }> {
    const site = join(folder, "served");
    mkdirSync(join(folder, "dist/data"));
    writeFileSync(join(folder, "dist/index.html"), "home");
    writeFileSync(join(folder, "dist/404.html"), "missing");
    writeFileSync(join(folder, "dist/data/a.json"), "[1]");
    writeFileSync(join(folder, "dist/_headers"), "/*\n  X-Robots-Tag: noindex\n  X-Content-Type-Options: nosniff\n");
    cpSync(join(folder, "dist"), join(site, "dist"), { recursive: true });
    change();
    const s = createServer();
    const port = await listen(s);
    await new Promise((r) => s.close(r));
    const server = spawn(process.execPath, [resolve(process.cwd(), "scripts/serve-dist.mjs"), String(port)], { cwd: site });
    try {
      await vi.waitFor(() => fetch(`http://127.0.0.1:${port}/`), { timeout: 8000, interval: 50 });
      return spawnSync(process.execPath, [resolve(process.cwd(), "scripts/check-live.mjs"), `http://127.0.0.1:${port}`], {
        cwd: folder,
        encoding: "utf8",
        timeout: 20_000,
      });
    } finally {
      server.kill();
    }
  }
  const served = (file: string) => join(folder, "served/dist", file);

  it("passes when the address serves the build", async () => {
    const r = await check(() => undefined);
    expect(r.stdout).toContain("PASS  3 files, 0 links, 0 problem(s)");
    expect(r.status).toBe(0);
  }, 20_000);

  it.each([
    ["another version of a file", "/data/a.json differs from dist/data/a.json", () => writeFileSync(served("data/a.json"), "[2]")],
    ["a missing file", "/data/a.json answered 404, not 200", () => rmSync(served("data/a.json"))],
    ["no headers", "/ has not the header x-robots-tag: noindex", () => writeFileSync(served("_headers"), "")],
    ["one header lost", "/ has not the header x-content-type-options: nosniff", () =>
      writeFileSync(served("_headers"), "/*\n  X-Robots-Tag: noindex\n")],
    ["a build that lost its noindex", "dist/_headers has no noindex", () =>
      writeFileSync(join(folder, "dist/_headers"), "/*\n  X-Content-Type-Options: nosniff\n")],
    ["a page where there should be none", "/no-such-page answered 200, not 404", () => writeFileSync(served("no-such-page"), "missing")],
    ["a hidden file of the build", "/.vite/manifest.json answered 200, not 404", () => {
      mkdirSync(served(".vite"));
      writeFileSync(served(".vite/manifest.json"), "{}");
    }],
  ])("fails on %s", async (_, said, change) => {
    const r = await check(change);
    expect(r.stdout).toContain(said);
    expect(r.status).toBe(1);
  }, 20_000);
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
