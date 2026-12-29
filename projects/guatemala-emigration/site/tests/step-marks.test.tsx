// Tests for what map steps 3 and 4 add (M9, src/map/StepMarks.tsx), on the committed data: docs/ui-plan.md says step 3
// names the top departments and step 4 grows each year by its count.
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { cleanup, render } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";
import type { Board, Gap, Years } from "../src/data/types";
import { parseTopology, RAIL_X } from "../src/map/geometry";
import { MapLegend } from "../src/map/MapLegend";
import { MapStage, stageTitle } from "../src/map/MapStage";
import { barLength, MAX_BAR } from "../src/map/StepMarks";

afterEach(cleanup);

const read = (p: string): unknown => JSON.parse(readFileSync(resolve(process.cwd(), p), "utf8"));
const shapes = parseTopology(read("public/geo/muni2002.topo.json"));
const board = read("public/data/tablero.json") as Board;
const years = read("public/data/anios.json") as Years;
const gap = read("public/data/brecha.json") as Gap;
const stage = (step: number, b = board, y = years) =>
  render(<MapStage shapes={shapes} board={b} years={y} step={step} gap={gap} />).container;
const names = (c: HTMLElement) =>
  [...c.querySelectorAll(".map-name")].map((t) => [...t.querySelectorAll("tspan")].map((s) => s.textContent));

describe("step 3", () => {
  it("names the three departments with the highest shares, and outlines them", () => {
    const c = stage(3);
    expect(names(c).sort()).toEqual([
      ["Huehuetenango", "11.28%"],
      ["Quiché", "7.99%"],
      ["Sololá", "7.54%"],
    ]);
    expect(c.querySelectorAll(".map-named path")).toHaveLength(3);
  });

  it("follows the data, not fixed departments", () => {
    const b = { ...board, departamentos: board.departamentos.map((d) => (d.id === 3 ? { ...d, porcentaje: 12 } : d)) };
    const shown = names(stage(3, b)).map(([n]) => n);
    expect(shown).toContain("Sacatepéquez");
    expect(shown).not.toContain("Sololá");
  });

  it("names nothing at the other steps", () => {
    for (const s of [0, 1, 2, 4, 5]) expect(stage(s).querySelector(".map-names, .map-named"), `step ${s}`).toBeNull();
  });
});

describe("step 4", () => {
  it("draws one bar per year from the rail, as long as its count, and writes the count", () => {
    const c = stage(4);
    const max = Math.max(...years.nacional.map((v) => v ?? 0));
    const bars = [...c.querySelectorAll(".map-bar")];
    expect(bars.map((b) => b.getAttribute("data-anio"))).toEqual(years.anios);
    bars.forEach((b, i) => {
      const width = Number(b.getAttribute("width"));
      expect(width).toBeCloseTo((MAX_BAR * (years.nacional[i] ?? 0)) / max, 6);
      expect(Number(b.getAttribute("x")) + width).toBeCloseTo(RAIL_X, 6);
    });
    expect([...c.querySelectorAll(".map-bar-count")].map((t) => t.textContent)).toEqual(
      years.nacional.map((v) => (v ?? 0).toLocaleString("en-US")),
    );
    expect(c.querySelectorAll(".map-bar-undeclared")).toHaveLength(1);
  });

  it("draws no bar for a hidden year and says it is hidden", () => {
    const c = stage(4, board, { ...years, nacional: years.nacional.map((v, i) => (i === 0 ? null : v)) });
    expect(c.querySelector('.map-bar[data-anio="2008"]')).toBeNull();
    expect(c.querySelector(".map-bar-count")?.textContent).toBe("Hidden");
    expect(barLength(null, 10)).toBe(0);
    expect(barLength(5, 0)).toBe(0);
  });

  it("draws no bars at the other steps", () => {
    for (const s of [0, 1, 2, 3, 5]) expect(stage(s).querySelector(".map-bars"), `step ${s}`).toBeNull();
  });

  it("explains the bars in the legend, at that step only", () => {
    const lines = (s: number) =>
      render(<MapLegend board={board} step={s} />).container.querySelector(".map-legend-lines")?.textContent;
    expect(lines(4)).toContain("Bars: each year's total.");
    expect(lines(3)).not.toContain("Bars");
  });
});

it("says in the stage's title what each of the two steps adds", () => {
  expect(stageTitle(3)).toBe(`${stageTitle(2)}; the three highest shares are named`);
  expect(stageTitle(4)).toBe(`${stageTitle(2)}, with a bar for each year's total`);
});
