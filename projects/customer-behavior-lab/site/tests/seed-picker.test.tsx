import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { MemoryRouter, useLocation } from "react-router";
import { afterEach, describe, expect, test, vi } from "vitest";
import { MAX_SEED, nextSeed, parseSeedParam, useSeed } from "../src/app/seed";
import { shownType, TypePicker, type TypeSummary } from "../src/chapters/TypePicker";

afterEach(cleanup);

describe("parseSeedParam", () => {
  test("plain decimals from 0 to 2^32 - 1", () => {
    expect(parseSeedParam("0")).toBe(0);
    expect(parseSeedParam("42")).toBe(42);
    expect(parseSeedParam("4294967295")).toBe(MAX_SEED);
  });

  test.each([null, "", "4294967296", "12345678901", "-1", "+1", "01", "1.5", " 1", "1e3", "abc"])("refuses %j", (v) => {
    expect(parseSeedParam(v)).toBeNull();
  });
});

describe("nextSeed", () => {
  test("one step of the 32-bit LCG", () => {
    expect(nextSeed(0)).toBe(1013904223);
    expect(nextSeed(1)).toBe(1015568748);
    expect(nextSeed(MAX_SEED)).toBe((1013904223 - 1664525 + 2 ** 32) % 2 ** 32);
  });

  test("stays a valid seed and does not repeat soon", () => {
    const seen = new Set<number>();
    let s = 20251130;
    for (let i = 0; i < 1000; i++) {
      s = nextSeed(s);
      expect(Number.isInteger(s) && s >= 0 && s <= MAX_SEED).toBe(true);
      seen.add(s);
    }
    expect(seen.size).toBe(1000);
  });
});

function Probe({ fallback }: { fallback: number }) {
  const [seed, runAgain] = useSeed(fallback);
  const location = useLocation();
  return (
    <>
      <output>{seed}</output>
      <span data-testid="search">{location.search}</span>
      <button type="button" onClick={runAgain}>
        Run again
      </button>
    </>
  );
}

const at = (entry: string, fallback = 7) =>
  render(
    <MemoryRouter initialEntries={[entry]}>
      <Probe fallback={fallback} />
    </MemoryRouter>,
  );

describe("useSeed", () => {
  test("reads ?seed=, or the fallback when it is missing or invalid", () => {
    at("/try?seed=42");
    expect(screen.getByRole("status").textContent).toBe("42");
    cleanup();
    at("/try");
    expect(screen.getByRole("status").textContent).toBe("7");
    cleanup();
    at("/try?seed=-5");
    expect(screen.getByRole("status").textContent).toBe("7");
  });

  test("Run again writes the next seed and keeps the other parameters", () => {
    at("/try?type=3&seed=42");
    fireEvent.click(screen.getByRole("button", { name: "Run again" }));
    expect(screen.getByRole("status").textContent).toBe(String(nextSeed(42)));
    expect(screen.getByTestId("search").textContent).toBe(`?type=3&seed=${nextSeed(42)}`);
    fireEvent.click(screen.getByRole("button", { name: "Run again" }));
    expect(screen.getByRole("status").textContent).toBe(String(nextSeed(nextSeed(42))));
  });

  test("from the fallback, Run again starts the sequence there", () => {
    at("/try?type=2", 20251130);
    fireEvent.click(screen.getByRole("button", { name: "Run again" }));
    expect(screen.getByTestId("search").textContent).toBe(`?type=2&seed=${nextSeed(20251130)}`);
  });
});

const types: TypeSummary[] = [
  { type_id: 3, name: "Retired savers", yes_rate: 0.2 },
  { type_id: 1, name: "Young workers", yes_rate: 0.05 },
  { type_id: 2, name: "Students", yes_rate: 0.2 },
];

describe("shownType", () => {
  test("the chosen type wins", () => {
    expect(shownType(1, types)).toBe(1);
  });
  test("otherwise the highest yes-rate, the lowest type_id on a tie", () => {
    expect(shownType(null, types)).toBe(2);
    expect(shownType(null, [types[1] as TypeSummary])).toBe(1);
  });
  test("type 1 when there are no types", () => {
    expect(shownType(null, [])).toBe(1);
  });
});

describe("TypePicker", () => {
  test("a labelled select of the types in numeral order, with the value chosen", () => {
    render(<TypePicker types={types} value={3} onChange={() => undefined} />);
    const select = screen.getByRole("combobox", { name: "Type" }) as HTMLSelectElement;
    expect(Array.from(select.options).map((o) => [o.value, o.textContent])).toEqual([
      ["1", "1 · Young workers"],
      ["2", "2 · Students"],
      ["3", "3 · Retired savers"],
    ]);
    expect(select.value).toBe("3");
  });

  test("choosing calls onChange with the number", () => {
    const onChange = vi.fn();
    render(<TypePicker types={types} value={3} onChange={onChange} />);
    fireEvent.change(screen.getByRole("combobox", { name: "Type" }), { target: { value: "1" } });
    expect(onChange).toHaveBeenCalledWith(1);
  });
});
