// Tests for site/src/data/useJsonFile.ts (M8, B-094): one site file through a fake fetch, every state.
import { act, cleanup, renderHook, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { loadJsonFile, useJsonFile } from "../src/data/useJsonFile";

afterEach(cleanup);

/** A fetch that answers every URL with `status` and `body`, and records the URLs it was asked for. */
function reply(status: number, body = "") {
  const urls: string[] = [];
  const f = vi.fn((url: string) => {
    urls.push(url);
    return Promise.resolve(new Response(body, { status }));
  });
  return Object.assign(f, { urls });
}

describe("loadJsonFile", () => {
  it("fetches base + path once and returns the parsed JSON", async () => {
    const f = reply(200, '{"a":[1,2]}');
    expect(await loadJsonFile<{ a: number[] }>("/base/", "data/x.json", f)).toEqual({ a: [1, 2] });
    expect(f.urls).toEqual(["/base/data/x.json"]);
  });

  it("returns null for a missing file, not for other statuses", async () => {
    expect(await loadJsonFile("/b/", "data/x.json", reply(404))).toBeNull();
    await expect(loadJsonFile("/b/", "data/x.json", reply(500))).rejects.toThrow(
      "data/x.json request failed with status 500",
    );
    await expect(loadJsonFile("/b/", "data/x.json", reply(403))).rejects.toThrow("status 403");
  });

  it("throws on bad JSON", async () => {
    await expect(loadJsonFile("/b/", "data/x.json", reply(200, "{"))).rejects.toThrow();
  });
});

describe("useJsonFile", () => {
  it("goes from loading to ready", async () => {
    const f = reply(200, '{"n":3}');
    const { result } = renderHook(() => useJsonFile<{ n: number }>("/b/", "data/x.json", f));
    expect(result.current.state).toEqual({ status: "loading" });
    await waitFor(() => expect(result.current.state).toEqual({ status: "ready", data: { n: 3 } }));
    expect(f).toHaveBeenCalledTimes(1);
  });

  it("is empty for a missing file and an error for a failed one", async () => {
    const empty = renderHook(() => useJsonFile("/b/", "data/x.json", reply(404)));
    await waitFor(() => expect(empty.result.current.state).toEqual({ status: "empty" }));
    const bad = renderHook(() => useJsonFile("/b/", "data/x.json", reply(500)));
    await waitFor(() =>
      expect(bad.result.current.state).toEqual({
        status: "error",
        message: "data/x.json request failed with status 500",
      }),
    );
  });

  it("retry goes back to loading and fetches again", async () => {
    let calls = 0;
    const f = vi.fn(() => {
      calls += 1;
      return Promise.resolve(calls === 1 ? new Response("", { status: 500 }) : new Response('{"n":1}'));
    });
    const { result } = renderHook(() => useJsonFile<{ n: number }>("/b/", "data/x.json", f));
    await waitFor(() => expect(result.current.state.status).toBe("error"));
    act(() => result.current.retry());
    expect(result.current.state).toEqual({ status: "loading" });
    await waitFor(() => expect(result.current.state).toEqual({ status: "ready", data: { n: 1 } }));
    expect(f).toHaveBeenCalledTimes(2);
  });

  it("ignores a late answer for a path it no longer shows", async () => {
    const pending: Record<string, (r: Response) => void> = {};
    const f = vi.fn((url: string) => new Promise<Response>((r) => (pending[url] = r)));
    const { result, rerender } = renderHook(({ path }) => useJsonFile<{ n: number }>("/b/", path, f), {
      initialProps: { path: "data/old.json" },
    });
    rerender({ path: "data/new.json" });
    pending["/b/data/new.json"]?.(new Response('{"n":2}'));
    await waitFor(() => expect(result.current.state).toEqual({ status: "ready", data: { n: 2 } }));
    pending["/b/data/old.json"]?.(new Response('{"n":1}'));
    await new Promise((r) => setTimeout(r, 50));
    expect(result.current.state).toEqual({ status: "ready", data: { n: 2 } });
  });

});
