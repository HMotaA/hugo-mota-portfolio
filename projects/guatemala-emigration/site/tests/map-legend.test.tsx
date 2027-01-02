// Tests for site/src/map/steps.ts and site/src/map/MapLegend.tsx (M8, B-082), on the committed site data.
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";
import type { Board, Gap, Years } from "../src/data/types";
import { bandLabels, gapItems, MapLegend } from "../src/map/MapLegend";
import { GAP_CAVEAT, mapSteps } from "../src/map/steps";

const read = (p: string): unknown => JSON.parse(readFileSync(resolve(process.cwd(), p), "utf8"));
const board = read("public/data/tablero.json") as Board;
const years = read("public/data/anios.json") as Years;

// Each test renders its own legend; without this a shuffled order finds two.
afterEach(() => cleanup());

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
      "Huehuetenango is highest: 11.28% of its households listed someone who left in 2008 to 2018 and was still abroad in 2018, against 4.03% in all published municipalities. The shade is each department's share of households, from published municipalities only.",
      "Lines join departments to the years people left, weighted by people. Households listed 180,356 people who left in 2008 to 2018; 73.0% of them left in 2013 to 2018. People who came back are not counted. Destinations were not recorded.",
      "Huehuetenango 11.28%, Quiché 7.99% and Sololá 7.54% of households listed someone who left in 2008 to 2018 and was still abroad in 2018.",
      "The largest year of leaving is 2016: 27,182 people who were still abroad in 2018. Dates pile up on 2008, perhaps from answers of “ten years ago”; 2018 covers part of the year. Another 12,368 have no declared year; some may have left before 2008.",
    ]);
  });

  it("leaves a hidden national year out of the sums and drops the undeclared sentence when it is hidden", () => {
    const y: Years = { ...years, nacional: years.nacional.map((v, i) => (i === 8 || i === 11 ? null : v)) };
    const s = mapSteps(board, y);
    expect(s[1]?.text).toContain("Households listed 153,174 people who left in 2008 to 2018; 68.3% of them left in 2013 to 2018.");
    expect(s[3]?.text).toBe(
      "The largest year of leaving is 2017: 24,661 people who were still abroad in 2018. Dates pile up on 2008, perhaps from answers of “ten years ago”; 2018 covers part of the year.",
    );
  });

  it("names the highest shares, whatever order the file lists them in, not a fixed department", () => {
    const b: Board = { ...board, departamentos: [...board.departamentos].reverse() };
    expect(mapSteps(b, years)).toEqual(mapSteps(board, years));
    const top = { ...b, departamentos: b.departamentos.map((d) => (d.id === 3 ? { ...d, porcentaje: 12 } : d)) };
    expect(mapSteps(top, years)[0]?.text.startsWith("Sacatepéquez is highest: 12.00% of its households")).toBe(true);
    expect(mapSteps(top, years)[2]?.text.startsWith("Sacatepéquez 12.00%, Huehuetenango 11.28% and Quiché 7.99%")).toBe(true);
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
    expect(screen.getByText("Households with someone who left, 2008 to 2018 (%), published municipalities")).toBeTruthy();
    expect(screen.getByText("All published municipalities: 4.03%")).toBeTruthy();
    const items = [...container.querySelectorAll(".map-legend-bands li")];
    expect(items.map((li) => li.textContent)).toEqual(bandLabels(board.cortes));
    const swatches = [...container.querySelectorAll(".map-legend-swatch")];
    expect(swatches.map((s) => (s as HTMLElement).style.background)).toEqual([1, 2, 3, 4, 5].map((b) => `var(--data-seq-${b})`));
    for (const s of swatches) expect(s.getAttribute("aria-hidden")).toBe("true");
  });

  it("adds the line legend only from step 2", () => {
    const line =
      "Lines: people whom households listed as having left in 2008 to 2018 and still being abroad, by year of leaving; width by count. 2018* covers part of the year. No year: the year was not declared.";
    const { container, rerender } = render(<MapLegend board={board} step={1} />);
    expect(container.querySelector(".map-legend-lines")).toBeNull();
    rerender(<MapLegend board={board} step={2} />);
    expect(container.querySelector(".map-legend-lines")?.textContent).toBe(line);
  });
});

describe("the gap map step (B-090)", () => {
  const gap = read("public/data/brecha.json") as Gap;

  it("adds a fifth step only with gap data, written from it", () => {
    expect(mapSteps(board, years, null)).toHaveLength(4);
    const s = mapSteps(board, years, gap);
    expect(s).toHaveLength(5);
    expect(s[4]).toEqual({
      n: 5,
      heading: "More or less than predicted",
      text: "These are places to look at, not findings. The model marks places with more or less emigration than their 2002 conditions suggest: 15 municipalities more, 10 less and 289 no clear gap (90% level). Chance alone would mark about as many, and the model is not exact enough to tell if any are real. The places with less in Alta Verapaz count as one department-wide difference, not several. 17 are hatched: too few to publish.",
      note: "65 of the 331 municipalities of 2002 are in the 4 departments set aside to check the models. The study had already looked at them once, so on this map they are not a fresh test of the model.",
    });
  });

  it("says in its caveat what the README says", () => {
    const readme = readFileSync(resolve(process.cwd(), "../README.md"), "utf8").replace(/\s+/g, " ");
    // Figures and key words only: the README's sentences may be reworded.
    expect(readme).toMatch(/11 of Alta Verapaz's 16|Alta Verapaz's 11/);
    expect(readme).toMatch(/missed (its )?calibration limits/);
    expect(readme).toMatch(/33 of the 331[^.]*by chance/);
    for (const text of [readme, GAP_CAVEAT]) expect(text).toContain("one department-wide difference");
    expect(GAP_CAVEAT).toContain("in Alta Verapaz count as one");
    expect(GAP_CAVEAT).toContain("Chance alone would mark about as many");
    expect(GAP_CAVEAT).toContain("the model is not exact enough"); // the note under the table gives the slope and its limits
  });

  it("follows the gap data, not fixed numbers", () => {
    const g: Gap = { ...gap, nivel: 95, conteos: { more: 1, less: 2, none: 3, hidden: 4 }, municipios: gap.municipios.slice(0, 1) };
    expect(mapSteps(board, years, g)[4]?.text).toBe(
      "These are places to look at, not findings. The model marks places with more or less emigration than their 2002 conditions suggest: 1 municipalities more, 2 less and 3 no clear gap (95% level). Chance alone would mark about as many, and the model is not exact enough to tell if any are real. The places with less in Alta Verapaz count as one department-wide difference, not several. 4 are hatched: too few to publish.",
    );
    expect(mapSteps(board, years, g)[4]?.note).toMatch(/^0 of the 1 municipalities of 2002 are in the 4 departments/);
  });

  it("lists the four gap items with their fills and counts", () => {
    expect(gapItems(gap)).toEqual([
      { label: "More than predicted", fill: "var(--data-div-3)", count: 15 },
      { label: "Less than predicted", fill: "url(#map-dots)", count: 10 },
      { label: "No clear gap", fill: "var(--surface-3)", count: 289 },
      { label: "Too few to publish", fill: "url(#map-hatch)", count: 17 },
    ]);
  });

  it("swaps the band legend for the gap legend from step 5, and keeps the bands without gap data", () => {
    const { container, rerender } = render(<MapLegend board={board} step={5} gap={gap} />);
    expect(container.querySelector(".map-legend-title")?.textContent).toBe(
      "Municipalities, 2008–2018 emigration against the 2002 prediction (90% level)",
    );
    expect([...container.querySelectorAll(".map-legend-gap > li")].map((l) => l.textContent)).toEqual([
      "More than predicted: 15",
      "Less than predicted: 10",
      "No clear gap: 289",
      "Too few to publish: 17",
    ]);
    expect(container.querySelectorAll(".map-legend-gap rect")[3]?.getAttribute("fill")).toBe("url(#map-hatch)");
    expect(container.querySelector(".map-legend-bands")).toBeNull();
    expect(container.querySelector(".map-legend-national")).toBeNull();
    rerender(<MapLegend board={board} step={4} gap={gap} />);
    expect(container.querySelector(".map-legend-gap")).toBeNull();
    rerender(<MapLegend board={board} step={5} gap={null} />);
    expect(container.querySelector(".map-legend-bands")).not.toBeNull();
    cleanup();
  });
});
