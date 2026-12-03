import { act, cleanup, render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { afterEach, describe, expect, test, vi } from "vitest";
import engineJson from "../public/data/v1/engine.json";
import { BENCH_DELAY_MS, BenchNote } from "../src/chapters/BenchNote";
import type { EngineDoc } from "../src/data/schema-types";
import { benchReseed, median } from "../src/engine/bench";

const doc = engineJson as unknown as EngineDoc;

afterEach(() => {
  cleanup();
  vi.useRealTimers();
});

/** A clock that makes timed run k last durations[k] ms. */
function clock(durations: number[]) {
  let call = 0;
  return () => {
    const k = Math.floor(call / 2);
    const end = call % 2 === 1;
    call++;
    return 1000 * k + (end ? (durations[k] ?? 0) : 0);
  };
}

describe("median", () => {
  test("odd, even, unsorted and empty", () => {
    expect(median([5, 1, 9])).toBe(5);
    expect(median([5, 1, 9, 3])).toBe(4);
    expect(median([2])).toBe(2);
    expect(median([])).toBe(0);
  });
  test("leaves its input alone", () => {
    const v = [3, 1, 2];
    median(v);
    expect(v).toEqual([3, 1, 2]);
  });
});

describe("benchReseed", () => {
  test("times each run with the clock and takes the median", () => {
    const durations = [5, 1, 9, 3, 7, 2, 8, 4, 6, 10];
    const result = benchReseed(doc, 10, 2, clock(durations));
    expect(result.times).toEqual(durations);
    expect(result.median).toBe(5.5);
  });

  test("the run and warm-up counts are honoured", () => {
    const result = benchReseed(doc, 3, 0, clock([4, 2, 9]));
    expect(result).toEqual({ median: 4, times: [4, 2, 9] });
  });

  test("defaults: 10 timed runs on the real clock", () => {
    const result = benchReseed(doc);
    expect(result.times).toHaveLength(10);
    expect(result.times.every((t) => t > 0)).toBe(true);
  });
});

const note = (entry: string, d: EngineDoc | null) =>
  render(
    <MemoryRouter initialEntries={[entry]}>
      <BenchNote doc={d} />
    </MemoryRouter>,
  );

describe("BenchNote", () => {
  test("nothing without ?bench", () => {
    note("/try", doc);
    expect(screen.queryByRole("status")).toBeNull();
  });

  test("with ?bench: a waiting line, then the median after the delay", () => {
    vi.useFakeTimers();
    note("/try?type=3&bench", doc);
    expect(screen.getByRole("status").textContent).toBe("Timing 10 reseeds…");
    act(() => {
      vi.advanceTimersByTime(BENCH_DELAY_MS - 1);
    });
    expect(screen.getByRole("status").textContent).toBe("Timing 10 reseeds…");
    act(() => {
      vi.advanceTimersByTime(1);
    });
    expect(screen.getByRole("status").textContent).toMatch(
      /^Reseed of 200 futures: median \d+ ms over 10 runs, after 2 warm-ups\.$/,
    );
  });

  test("waits for the engine", () => {
    vi.useFakeTimers();
    note("/try?bench", null);
    act(() => {
      vi.advanceTimersByTime(5000);
    });
    expect(screen.getByRole("status").textContent).toBe("Timing 10 reseeds…");
  });

  test("leaving before the delay cancels the timing", () => {
    vi.useFakeTimers();
    const clear = vi.spyOn(globalThis, "clearTimeout");
    const { unmount } = note("/try?bench", doc);
    unmount();
    expect(clear).toHaveBeenCalled();
  });
});
