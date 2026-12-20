// Tests for site/src/map/steps.ts and site/src/map/MapLegend.tsx (M8, B-082), on the committed site data.
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import type { Board, Years } from "../src/data/types";
import { bandLabels, MapLegend } from "../src/map/MapLegend";
import { mapSteps } from "../src/map/steps";

const read = (p: string): unknown => JSON.parse(readFileSync(resolve(process.cwd(), p), "utf8"));
const board = read("public/data/tablero.json") as Board;
const years = read("public/data/anios.json") as Years;

describe("mapSteps", () => {
  const steps = mapSteps(board, years);

  it("has four numbered steps with their headings", () => {
    expect(steps.map((s) => [s.n, s.heading])).toEqual([
      [1, "Where"],
      [2, "When they left"],
      [3, "The highest shares"],
      [4, "Year by year"],
    ]);
  });

  it("writes every sentence from the committed data", () => {
    expect(steps.map((s) => s.text)).toEqual([
      "Huehuetenango leads: 11.28% of its households had someone abroad in 2018, against 4.03% nationally. The shade is each department's share of households, from published municipalities only.",
      "Each line runs from a department to the year its emigrants left, weighted by people. Of the 180,356 still abroad in 2018 with a declared year, 73.0% left in 2013 to 2018. The census does not record where they went.",
      "Huehuetenango 11.28%, Quiché 7.99% and Sololá 7.54% of households had someone abroad in 2018.",
      "The largest year is 2016, with 27,182 people still abroad in 2018. Earlier years count only those who had not returned by 2018, so they are undercounted by design, and 2018 covers part of the year. 12,368 people have no declared year.",
    ]);
  });

  it("leaves a hidden national year out of the sums and drops the undeclared sentence when it is hidden", () => {
    const y: Years = { ...years, nacional: years.nacional.map((v, i) => (i === 8 || i === 11 ? null : v)) };
    const s = mapSteps(board, y);
    expect(s[1]?.text).toContain("Of the 153,174 still abroad in 2018 with a declared year, 68.3% left in 2013 to 2018.");
    expect(s[3]?.text).toBe(
      "The largest year is 2017, with 24,661 people still abroad in 2018. Earlier years count only those who had not returned by 2018, so they are undercounted by design, and 2018 covers part of the year.",
    );
  });

  it("follows the board's order, not a fixed department", () => {
    const b: Board = { ...board, departamentos: [...board.departamentos].reverse() };
    expect(mapSteps(b, years)[0]?.text.startsWith("Sacatepéquez leads: 0.73% of its households")).toBe(true);
  });
});

describe("bandLabels", () => {
  it("labels the five bands of the committed breaks", () => {
    expect(bandLabels(board.cortes)).toEqual([
      "Under 2%",
      "2% to under 3%",
      "3% to under 5%",
      "5% to under 7%",
      "7% or more",
    ]);
  });

  it("keeps one decimal when a break has one, and returns nothing for no breaks", () => {
    expect(bandLabels([2.5, 4])).toEqual(["Under 2.5%", "2.5% to under 4%", "4% or more"]);
    expect(bandLabels([])).toEqual([]);
  });
});

describe("MapLegend", () => {
  it("states the unit and base, the national share and one swatch per band", () => {
    const { container } = render(<MapLegend board={board} step={1} />);
    expect(screen.getByText("Households with someone abroad in 2018 (%), published municipalities")).toBeTruthy();
    expect(screen.getByText("National: 4.03%")).toBeTruthy();
    const items = [...container.querySelectorAll(".map-legend-bands li")];
    expect(items.map((li) => li.textContent)).toEqual(bandLabels(board.cortes));
    const swatches = [...container.querySelectorAll(".map-legend-swatch")];
    expect(swatches.map((s) => (s as HTMLElement).style.background)).toEqual([1, 2, 3, 4, 5].map((b) => `var(--data-seq-${b})`));
    for (const s of swatches) expect(s.getAttribute("aria-hidden")).toBe("true");
  });

  it("adds the line legend only from step 2", () => {
    const line =
      "Lines: people still abroad in 2018, by year of leaving; width by count. 2018* covers part of the year. No year: the year was not declared.";
    const { container, rerender } = render(<MapLegend board={board} step={1} />);
    expect(container.querySelector(".map-legend-lines")).toBeNull();
    rerender(<MapLegend board={board} step={2} />);
    expect(container.querySelector(".map-legend-lines")?.textContent).toBe(line);
  });
});
