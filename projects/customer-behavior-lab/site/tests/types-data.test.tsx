import { renderHook, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";
import typesJson from "../public/data/v1/types.json";
import { loadTypes, resetTypesData, typesData, useTypesData } from "../src/data/typesData";
import type { TypesDoc } from "../src/data/schema-types";

const doc = typesJson as TypesDoc;

function stubFetch(body: unknown, ok = true, status = 200) {
  const fetchMock = vi.fn(async () => ({ ok, status, json: async () => body }));
  vi.stubGlobal("fetch", fetchMock);
  return fetchMock;
}

beforeEach(() => resetTypesData());
afterEach(() => vi.unstubAllGlobals());

describe("loadTypes", () => {
  test("fetches types.json only, from the base path", async () => {
    const asked: string[] = [];
    const data = await loadTypes("/base", async (url) => {
      asked.push(url);
      return doc;
    });
    expect(asked).toEqual(["/base/types.json"]);
    expect(data.types).toHaveLength(10);
  });

  test("defaults to /data/v1 and the browser fetch", async () => {
    const fetchMock = stubFetch(doc);
    await expect(loadTypes()).resolves.toBe(doc);
    expect(fetchMock).toHaveBeenCalledWith("/data/v1/types.json");
  });

  test("rejects the wrong contract, naming the file", async () => {
    await expect(loadTypes("/b", async () => ({ ...doc, contract: "site-data/v0" }))).rejects.toThrow(/types\.json.*site-data\/v0/);
  });
});

describe("the shared load", () => {
  test("typesData() fetches once per visit; resetTypesData() starts again", async () => {
    const fetchMock = stubFetch(doc);
    const first = typesData();
    expect(typesData()).toBe(first);
    await first;
    resetTypesData();
    await typesData();
    expect(fetchMock).toHaveBeenCalledTimes(2);
  });

  test("useTypesData gives null, null while loading, then the data", async () => {
    stubFetch(doc);
    const { result } = renderHook(() => useTypesData());
    expect(result.current).toEqual({ data: null, error: null });
    await waitFor(() => expect(result.current.data).toBe(doc));
  });

  test("useTypesData reports a failed load as a message", async () => {
    stubFetch(null, false, 503);
    const { result } = renderHook(() => useTypesData());
    await waitFor(() => expect(result.current.error).toBe("/data/v1/types.json: HTTP 503"));
  });

  test("useTypesData ignores a load that ends after unmount", async () => {
    let finish: (value: unknown) => void = () => undefined;
    vi.stubGlobal("fetch", vi.fn(() => new Promise((resolve) => (finish = resolve))));
    const { result, unmount } = renderHook(() => useTypesData());
    unmount();
    finish({ ok: true, status: 200, json: async () => doc });
    await typesData();
    expect(result.current).toEqual({ data: null, error: null });
  });
});
