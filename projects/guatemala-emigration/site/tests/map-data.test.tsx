// Tests for site/src/map/useMapData.ts (M8, B-083): the committed files served by a fake fetch.
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { act, cleanup, renderHook, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { DATA_PATHS, loadMapData, useMapData } from "../src/map/useMapData";

afterEach(cleanup);

const files: Record<string, string> = Object.fromEntries(
  Object.values(DATA_PATHS).map((p) => [p, readFileSync(resolve(process.cwd(), "public", p), "utf8")]),
);

/** A fetch that serves the committed files under /base/, with per-path overrides of the status or body. */
function fakeFetch(over: Record<string, { status?: number; body?: string }> = {}) {
  return vi.fn((url: string) => {
    const path = url.replace(/^\/base\//, "");
    const o = over[path] ?? {};
    const status = o.status ?? (path in files ? 200 : 404);
    return Promise.resolve(new Response(o.body ?? files[path] ?? "", { status }));
  });
}

describe("loadMapData", () => {
  it("loads the four files from the base path", async () => {
    const f = fakeFetch();
    const d = await loadMapData("/base/", f);
    expect(f.mock.calls.map((c) => c[0])).toEqual([
      "/base/geo/muni2002.topo.json",
      "/base/data/tablero.json",
      "/base/data/anios.json",
      "/base/data/brecha.json",
    ]);
    expect(d?.shapes.departamentos.features).toHaveLength(22);
    expect(d?.board.departamentos[0]?.nombre).toBe("Huehuetenango");
    expect(d?.years.anios).toHaveLength(12);
    expect(d?.gap.conteos).toEqual({ more: 15, less: 10, none: 289, hidden: 17 });
  });

  it("returns null when any file is missing", async () => {
    expect(await loadMapData("/base/", fakeFetch({ "data/anios.json": { status: 404 } }))).toBeNull();
    expect(await loadMapData("/base/", fakeFetch({ "data/brecha.json": { status: 404 } }))).toBeNull();
  });

  it("throws on another failed status, on bad JSON and on a bad topology", async () => {
    await expect(loadMapData("/base/", fakeFetch({ "data/tablero.json": { status: 500 } }))).rejects.toThrow(
      "map data request failed with status 500",
    );
    await expect(loadMapData("/base/", fakeFetch({ "data/tablero.json": { body: "{" } }))).rejects.toThrow();
    await expect(
      loadMapData("/base/", fakeFetch({ "geo/muni2002.topo.json": { body: '{"type":"X"}' } })),
    ).rejects.toThrow("map data is not a topology");
  });

  it("prefers empty over error when one file is missing and another failed", async () => {
    const f = fakeFetch({ "data/anios.json": { status: 404 }, "data/tablero.json": { status: 500 } });
    expect(await loadMapData("/base/", f)).toBeNull();
  });
});

describe("useMapData", () => {
  it("goes from loading to ready", async () => {
    const f = fakeFetch();
    const { result } = renderHook(() => useMapData("/base/", f));
    expect(result.current.state.status).toBe("loading");
    await waitFor(() => expect(result.current.state.status).toBe("ready"));
  });

  it("reports empty when a file is missing", async () => {
    const f = fakeFetch({ "geo/muni2002.topo.json": { status: 404 } });
    const { result } = renderHook(() => useMapData("/base/", f));
    await waitFor(() => expect(result.current.state.status).toBe("empty"));
  });

  it("reports the error, then loads again on retry", async () => {
    let fail = true;
    const ok = fakeFetch();
    const f = vi.fn((url: string) => (fail ? Promise.reject(new Error("network down")) : ok(url)));
    const { result } = renderHook(() => useMapData("/base/", f));
    await waitFor(() => expect(result.current.state).toEqual({ status: "error", message: "network down" }));
    fail = false;
    act(() => result.current.retry());
    await waitFor(() => expect(result.current.state.status).toBe("ready"));
    expect(f).toHaveBeenCalledTimes(8);
  });

  it("shows loading again while a retry is in flight", async () => {
    let release: () => void = () => undefined;
    const ok = fakeFetch();
    let calls = 0;
    const f = vi.fn((url: string) => {
      calls += 1;
      if (calls <= 4) return Promise.reject(new Error("down"));
      return new Promise<Response>((r) => {
        release = () => void ok(url).then(r);
      });
    });
    const { result } = renderHook(() => useMapData("/base/", f));
    await waitFor(() => expect(result.current.state.status).toBe("error"));
    act(() => result.current.retry());
    expect(result.current.state.status).toBe("loading");
    release();
  });
});

describe("useMapData with the default fetch", () => {
  it("fetches each file once and stays ready across re-renders", async () => {
    const f = fakeFetch();
    vi.stubGlobal("fetch", f);
    try {
      const { result, rerender } = renderHook(() => useMapData("/base/"));
      await waitFor(() => expect(result.current.state.status).toBe("ready"));
      rerender();
      rerender();
      await new Promise((r) => setTimeout(r, 20));
      expect(f).toHaveBeenCalledTimes(4);
      expect(result.current.state.status).toBe("ready");
    } finally {
      vi.unstubAllGlobals();
    }
  });
});

describe("useMapData race", () => {
  it("ignores a stale load that fails after a retry has succeeded", async () => {
    const ok = fakeFetch();
    let failOld: () => void = () => undefined;
    let calls = 0;
    const f = vi.fn((url: string) => {
      calls += 1;
      if (calls <= 4) {
        return new Promise<Response>((_, reject) => {
          const prev = failOld;
          failOld = () => {
            prev();
            reject(new Error("stale"));
          };
        });
      }
      return ok(url);
    });
    const { result } = renderHook(() => useMapData("/base/", f));
    act(() => result.current.retry());
    await waitFor(() => expect(result.current.state.status).toBe("ready"));
    await act(async () => {
      failOld();
      await new Promise((r) => setTimeout(r, 10));
    });
    expect(result.current.state.status).toBe("ready");
  });
});
