/** B-055: the engine's futures come from a Web Worker, with the main thread as the fallback. jsdom has no Worker, so
 * the fallback path runs as is and the worker path runs against a fake Worker that answers like the real one. */
import { act, renderHook, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, test, vi } from "vitest";
import engineJson from "../public/data/v1/engine.json";
import type { EngineDoc } from "../src/data/schema-types";
import { runEngine } from "../src/engine/run";
import { drawRun, resetRuns, useRun } from "../src/engine/useRun";

const doc = engineJson as unknown as EngineDoc;

afterEach(() => {
  resetRuns();
  vi.unstubAllGlobals();
});

/** A stand-in for the engine worker: answers each request with runEngine, as worker.ts does, or fails on demand. */
class FakeWorker {
  static made: FakeWorker[] = [];
  static failing = false;
  onmessage: ((event: MessageEvent) => void) | null = null;
  onerror: ((event: Event) => void) | null = null;
  requests: { id: number; seed: number }[] = [];
  terminated = false;
  constructor(
    public url: URL | string,
    public options?: WorkerOptions,
  ) {
    FakeWorker.made.push(this);
  }
  postMessage(request: { id: number; doc: EngineDoc; seed: number }) {
    this.requests.push({ id: request.id, seed: request.seed });
    setTimeout(() => {
      if (FakeWorker.failing) this.onerror?.(new Event("error"));
      else this.onmessage?.({ data: { id: request.id, run: runEngine(request.doc, request.seed) } } as MessageEvent);
    }, 0);
  }
  terminate() {
    this.terminated = true;
  }
}

function useFakeWorker(failing = false) {
  FakeWorker.made = [];
  FakeWorker.failing = failing;
  vi.stubGlobal("Worker", FakeWorker);
}

describe("drawRun without workers (the main-thread fallback)", () => {
  test("gives the same futures as runEngine", async () => {
    vi.stubGlobal("Worker", undefined);
    const run = await drawRun(doc, 42);
    const direct = runEngine(doc, 42);
    expect(run.seed).toBe(42);
    expect(Array.from(run.A)).toEqual(Array.from(direct.A));
  });

  test("draws after the current task, never inside it", async () => {
    vi.stubGlobal("Worker", undefined);
    let done = false;
    const pending = drawRun(doc, 5).then(() => {
      done = true;
    });
    await Promise.resolve();
    expect(done).toBe(false);
    await pending;
    expect(done).toBe(true);
  });

  test("keeps the last run: the same seed returns the same object", async () => {
    vi.stubGlobal("Worker", undefined);
    const first = await drawRun(doc, 9);
    expect(await drawRun(doc, 9)).toBe(first);
    expect(await drawRun(doc, 10)).not.toBe(first);
  });
});

describe("drawRun with a worker", () => {
  test("one module worker, made once, answers every request", async () => {
    useFakeWorker();
    const a = await drawRun(doc, 1);
    const b = await drawRun(doc, 2);
    expect(FakeWorker.made).toHaveLength(1);
    expect(FakeWorker.made[0]?.options).toEqual({ type: "module" });
    expect(String(FakeWorker.made[0]?.url)).toMatch(/worker\.ts/);
    expect(FakeWorker.made[0]?.requests.map((r) => r.seed)).toEqual([1, 2]);
    expect(Array.from(a.A)).toEqual(Array.from(runEngine(doc, 1).A));
    expect(b.seed).toBe(2);
  });

  test("answers reach the request that asked, by id", async () => {
    useFakeWorker();
    const [a, b] = await Promise.all([drawRun(doc, 3), drawRun(doc, 4)]);
    expect(a.seed).toBe(3);
    expect(b.seed).toBe(4);
  });

  test("a failing worker falls back to the main thread, now and later", async () => {
    useFakeWorker(true);
    const run = await drawRun(doc, 6);
    expect(Array.from(run.A)).toEqual(Array.from(runEngine(doc, 6).A));
    expect(FakeWorker.made[0]?.terminated).toBe(true);
    await drawRun(doc, 7);
    expect(FakeWorker.made).toHaveLength(1);
  });

  test("a worker that can't be made falls back to the main thread", async () => {
    vi.stubGlobal(
      "Worker",
      vi.fn(() => {
        throw new Error("blocked");
      }),
    );
    expect((await drawRun(doc, 8)).seed).toBe(8);
  });
});

describe("useRun", () => {
  test("null while there is no data, then null while drawing, then the run", async () => {
    vi.stubGlobal("Worker", undefined);
    const { result, rerender } = renderHook(({ d, seed }) => useRun(d, seed), {
      initialProps: { d: null as EngineDoc | null, seed: 42 },
    });
    expect(result.current).toBeNull();
    rerender({ d: doc, seed: 42 });
    expect(result.current).toBeNull();
    await waitFor(() => expect(result.current?.seed).toBe(42));
  });

  test("a new seed shows null until its own run arrives, never the old one", async () => {
    vi.stubGlobal("Worker", undefined);
    const { result, rerender } = renderHook(({ seed }) => useRun(doc, seed), { initialProps: { seed: 11 } });
    await waitFor(() => expect(result.current?.seed).toBe(11));
    rerender({ seed: 12 });
    expect(result.current).toBeNull();
    await waitFor(() => expect(result.current?.seed).toBe(12));
  });

  test("a second chapter with the same seed gets the kept run at once", async () => {
    vi.stubGlobal("Worker", undefined);
    const first = renderHook(() => useRun(doc, 21));
    await waitFor(() => expect(first.result.current?.seed).toBe(21));
    const second = renderHook(() => useRun(doc, 21));
    expect(second.result.current).toBe(first.result.current);
  });

  test("an unmounted chapter ignores a run that arrives late", async () => {
    vi.stubGlobal("Worker", undefined);
    const error = vi.spyOn(console, "error").mockImplementation(() => undefined);
    const { unmount } = renderHook(() => useRun(doc, 31));
    unmount();
    await act(async () => {
      await drawRun(doc, 31);
    });
    expect(error).not.toHaveBeenCalled();
    error.mockRestore();
  });
});
