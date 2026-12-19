import { renderHook, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";
import engineJson from "../public/data/v1/engine.json";
import { chapterNumber } from "../src/app/chapters";
import { engineData, loadEngineData, resetEngineData, useEngineData } from "../src/data/engineData";
import { defaultFetch } from "../src/data/load";
import type { EngineDoc } from "../src/data/schema-types";

const doc = engineJson as unknown as EngineDoc;

/** A copy of the document with one table field cut short by one value. */
function shortened(name: "R" | "B" | "S", field: "alpha" | "beta" | "n_w"): EngineDoc {
  const copy = structuredClone(doc);
  copy.cells[name][field] = copy.cells[name][field].slice(1);
  return copy;
}

function stubFetch(body: unknown, ok = true, status = 200) {
  const fetchMock = vi.fn(async (url: string) => ({ ok, status, url, json: async () => body }));
  vi.stubGlobal("fetch", fetchMock);
  return fetchMock;
}

beforeEach(() => resetEngineData());
afterEach(() => vi.unstubAllGlobals());

describe("loadEngineData", () => {
  test("fetches engine.json from the base path and returns the document", async () => {
    const asked: string[] = [];
    const data = await loadEngineData("/base", async (url) => {
      asked.push(url);
      return doc;
    });
    expect(asked).toEqual(["/base/engine.json"]);
    expect(data).toBe(doc);
    expect(data.cells.S.alpha).toHaveLength(640);
  });

  test("defaults to /data/v1 and the browser fetch", async () => {
    const fetchMock = stubFetch(doc);
    await expect(loadEngineData()).resolves.toBe(doc);
    expect(fetchMock).toHaveBeenCalledWith("/data/v1/engine.json");
  });

  test("rejects the wrong contract, naming the file", async () => {
    await expect(loadEngineData("/b", async () => ({ ...doc, contract: "site-data/v0" }))).rejects.toThrow(
      /engine\.json.*site-data\/v0/,
    );
    await expect(loadEngineData("/b", async () => null)).rejects.toThrow(/engine\.json/);
  });

  test.each([
    ["R", "alpha", 79, 80],
    ["B", "beta", 39, 40],
    ["S", "n_w", 639, 640],
    ["S", "alpha", 639, 640],
  ] as const)("rejects cells.%s.%s cut short", async (name, field, got, expected) => {
    await expect(loadEngineData("/b", async () => shortened(name, field))).rejects.toThrow(
      `engine.json: cells.${name}.${field} holds ${got} values, expected ${expected}`,
    );
  });

  test("passes an HTTP error through", async () => {
    stubFetch(null, false, 404);
    await expect(loadEngineData()).rejects.toThrow("/data/v1/engine.json: HTTP 404");
  });
});

describe("the shared load", () => {
  test("engineData() fetches once per visit; resetEngineData() starts again", async () => {
    const fetchMock = stubFetch(doc);
    const first = engineData();
    expect(engineData()).toBe(first);
    await first;
    expect(fetchMock).toHaveBeenCalledTimes(1);
    resetEngineData();
    await engineData();
    expect(fetchMock).toHaveBeenCalledTimes(2);
  });

  test("useEngineData gives null, null while loading, then the data", async () => {
    stubFetch(doc);
    const { result } = renderHook(() => useEngineData());
    expect(result.current).toEqual({ data: null, error: null });
    await waitFor(() => expect(result.current.data).toBe(doc));
    expect(result.current.error).toBeNull();
  });

  test("useEngineData reports a failed load as a message", async () => {
    stubFetch(null, false, 500);
    const { result } = renderHook(() => useEngineData());
    await waitFor(() => expect(result.current.error).toBe("/data/v1/engine.json: HTTP 500"));
    expect(result.current.data).toBeNull();
  });

  test("useEngineData ignores a load that ends after unmount", async () => {
    let finish: (value: unknown) => void = () => undefined;
    vi.stubGlobal("fetch", vi.fn(() => new Promise((resolve) => (finish = resolve))));
    const { result, unmount } = renderHook(() => useEngineData());
    unmount();
    finish({ ok: true, status: 200, json: async () => doc });
    await engineData();
    expect(result.current).toEqual({ data: null, error: null });
  });

  test("defaultFetch is the loader's fetch", () => {
    expect(typeof defaultFetch).toBe("function");
  });
});

describe("chapterNumber", () => {
  test("finds chapters 1-7 and refuses any other number", () => {
    expect(chapterNumber(4).path).toBe("/why");
    expect(chapterNumber(5).title).toBe("What would my offer do?");
    expect(chapterNumber(7).path).toBe("/built");
    expect(() => chapterNumber(8)).toThrow("No chapter 8");
    expect(() => chapterNumber(0)).toThrow("No chapter 0");
  });
});
