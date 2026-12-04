/** M6d: the type picker holds its place while the types load, so nothing below it moves. */
import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";
import { TypePicker } from "../src/chapters/TypePicker";

afterEach(cleanup);

test("before the types arrive: the same labelled control, disabled, reading Loading…", () => {
  render(<TypePicker types={[]} value={1} onChange={vi.fn()} />);
  const select = screen.getByRole("combobox", { name: "Type" }) as HTMLSelectElement;
  expect(select.disabled).toBe(true);
  expect([...select.options].map((o) => o.textContent)).toEqual(["Loading…"]);
});

test("once they arrive: enabled, one option per type, no Loading… option", () => {
  const types = [
    { type_id: 2, name: "Young manual workers", yes_rate: 0.06 },
    { type_id: 1, name: "Older manual workers", yes_rate: 0.05 },
  ];
  render(<TypePicker types={types} value={2} onChange={vi.fn()} />);
  const select = screen.getByRole("combobox", { name: "Type" }) as HTMLSelectElement;
  expect(select.disabled).toBe(false);
  expect([...select.options].map((o) => o.textContent)).toEqual(["1 · Older manual workers", "2 · Young manual workers"]);
  expect(select.value).toBe("2");
});
