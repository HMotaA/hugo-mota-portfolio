import { cleanup, render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { afterEach, describe, expect, test } from "vitest";
import { FpsMeter, fpsFrom, MEASURE_MS, SETTLE_MS, wantsMeter } from "../src/app/FpsMeter";

afterEach(cleanup);

describe("fpsFrom", () => {
  test("frames minus one over the elapsed seconds", () => {
    expect(fpsFrom([0, 16.6667, 33.3333, 50, 66.6667])).toBeCloseTo(60, 3);
    expect(fpsFrom(Array.from({ length: 151 }, (_, i) => 1000 + i * 1000 / 30))).toBeCloseTo(30, 6);
  });
  test("no rate from fewer than two frames or no time", () => {
    expect(fpsFrom([])).toBe(0);
    expect(fpsFrom([5])).toBe(0);
    expect(fpsFrom([5, 5])).toBe(0);
  });
});

describe("wantsMeter", () => {
  test("only when the query has fps", () => {
    expect(wantsMeter("?fps")).toBe(true);
    expect(wantsMeter("?type=3&fps=1")).toBe(true);
    expect(wantsMeter("?type=3")).toBe(false);
    expect(wantsMeter("")).toBe(false);
    expect(wantsMeter("?fpsx=1")).toBe(false);
  });
  test("settles 2 s, measures 5 s", () => {
    expect([SETTLE_MS, MEASURE_MS]).toEqual([2000, 5000]);
  });
});

describe("FpsMeter", () => {
  test("invisible without ?fps", () => {
    render(<MemoryRouter initialEntries={["/types?type=3"]}><FpsMeter /></MemoryRouter>);
    expect(screen.queryByRole("status")).toBeNull();
  });
  test("with ?fps it shows a status that is measuring", () => {
    render(<MemoryRouter initialEntries={["/?fps"]}><FpsMeter /></MemoryRouter>);
    expect(screen.getByRole("status").textContent).toBe("Measuring speed…");
  });
});
