// Pointing at a department outlines it and draws no other shape again (2026-12-30): all of them were, on every move.
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { cleanup, render } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import type { Board, Gap, Years } from "../src/data/types";
import { parseTopology, pathOf } from "../src/map/geometry";
import { MapStage } from "../src/map/MapStage";

vi.mock("../src/map/geometry", async (original) => {
  const real = await original<typeof import("../src/map/geometry")>();
  return { ...real, pathOf: vi.fn(real.pathOf) };
});
afterEach(cleanup);

const read = (p: string): unknown => JSON.parse(readFileSync(resolve(process.cwd(), p), "utf8"));

it.each([1, 2, 3, 4, 5])("works out no shape again when the pointed department changes, at step %i", (step) => {
  const props = {
    shapes: parseTopology(read("public/geo/muni2002.topo.json")),
    board: read("public/data/tablero.json") as Board,
    years: read("public/data/anios.json") as Years,
    gap: read("public/data/brecha.json") as Gap,
    step,
  };
  const { container, rerender } = render(<MapStage {...props} />);
  const first = vi.mocked(pathOf).mock.calls.length;
  expect(first).toBeGreaterThan(0);
  rerender(<MapStage {...props} picked={13} />);
  expect(container.querySelector(".map-picked")?.getAttribute("d")).toBe(
    container.querySelector('.map-department[data-dept="13"]')?.getAttribute("d"),
  );
  expect(vi.mocked(pathOf).mock.calls.length).toBe(first);
});
