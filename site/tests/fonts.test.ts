/** B-055: a chapter opened directly waits for its fonts, at most a capped time, so its text doesn't jump. */
import { afterEach, describe, expect, test, vi } from "vitest";
import { FIRST_PAINT_FACES, FONT_WAIT_CAP_MS, fontsLoaded } from "../src/app/fonts";

afterEach(() => {
  vi.useRealTimers();
});

describe("fontsLoaded", () => {
  test("the faces are the page's display, body and data fonts at the weights the first paint uses", () => {
    expect(FIRST_PAINT_FACES).toEqual([
      '800 1em "Epilogue"',
      '400 1em "Inter"',
      '500 1em "Inter"',
      '600 1em "Inter"',
      '500 1em "IBM Plex Mono"',
    ]);
    expect(FONT_WAIT_CAP_MS).toBe(600);
  });

  test("asks for every face and resolves when they load", async () => {
    const load = vi.fn(() => Promise.resolve([] as FontFace[]));
    await expect(fontsLoaded({ load }, 10_000)).resolves.toBeUndefined();
    expect(load.mock.calls.map((call) => (call as unknown[])[0])).toEqual([...FIRST_PAINT_FACES]);
  });

  test("resolves at the cap when the fonts never arrive", async () => {
    vi.useFakeTimers();
    let done = false;
    void fontsLoaded({ load: () => new Promise<FontFace[]>(() => undefined) }, 600).then(() => {
      done = true;
    });
    await vi.advanceTimersByTimeAsync(599);
    expect(done).toBe(false);
    await vi.advanceTimersByTimeAsync(1);
    expect(done).toBe(true);
  });

  test("never rejects: a failed font load still lets the page draw", async () => {
    await expect(fontsLoaded({ load: () => Promise.reject(new Error("offline")) }, 10_000)).resolves.toBeUndefined();
  });

  test("without a font set (no document) it resolves at once", async () => {
    await expect(fontsLoaded(undefined, 10_000)).resolves.toBeUndefined();
  });
});
