// Tests for site/src/map/FigureTables.tsx (M9): the year lines and the gap map in text, on the committed site data.
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { cleanup, render, screen, within } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";
import type { Board, Gap, Years } from "../src/data/types";
import { PROJECT } from "../src/limits/Limits";
import { FigureTables } from "../src/map/FigureTables";

const read = (p: string): unknown => JSON.parse(readFileSync(resolve(process.cwd(), p), "utf8"));
const board = read("public/data/tablero.json") as Board;
const years = read("public/data/anios.json") as Years;
const gap = read("public/data/brecha.json") as Gap;

/** The cells of the named table's body rows. */
function rowsOf(name: RegExp): string[][] {
  const rows = within(screen.getByRole("table", { name })).getAllByRole("row").slice(1);
  return rows.map((r) => [...r.children].map((c) => c.textContent));
}

afterEach(() => cleanup());

describe("the year lines table", () => {
  it("gives every line's count, by department and year, as the file has it", () => {
    render(<FigureTables board={board} years={years} gap={gap} />);
    const table = screen.getByRole("table", { name: /^The lines on the map/ });
    expect(within(table).getAllByRole("columnheader").map((h) => h.textContent)).toEqual([
      "Department",
      ...years.anios.slice(0, -1),
      "Not declared",
    ]);
    const rows = rowsOf(/^The lines on the map/);
    expect(rows.map((r) => r[0])).toEqual(board.departamentos.map((d) => d.nombre));
    for (const [i, d] of board.departamentos.entries()) {
      const counts = years.departamentos.find((y) => y.id === d.id)?.conteos ?? [];
      expect(rows[i]?.slice(1)).toEqual(counts.map((c) => (c === null ? "Hidden" : c.toLocaleString("en"))));
    }
  });

  it("writes Hidden for a hidden count, never 0", () => {
    const y: Years = {
      ...years,
      departamentos: years.departamentos.map((d) => (d.id === 13 ? { ...d, conteos: d.conteos.map((c, i) => (i === 1 ? null : c)) } : d)),
    };
    render(<FigureTables board={board} years={y} gap={gap} />);
    expect(rowsOf(/^The lines on the map/)[0]?.[2]).toBe("Hidden");
  });
});

describe("the gap map table", () => {
  const NAME = /^Municipalities with more or less/;

  it("names each municipality the map colours, with its department and class, and nothing else", () => {
    render(<FigureTables board={board} years={years} gap={gap} />);
    const rows = rowsOf(NAME);
    // Every row, in file order, from the file: more first, then less.
    const department = new Map(board.departamentos.map((d) => [d.id, d.nombre]));
    const expected = (["more", "less"] as const).flatMap((clase) =>
      gap.municipios
        .filter((m) => m.clase === clase)
        .map((m) => [
          m.nombre,
          `${department.get(Math.floor(m.id / 100)) ?? "none"}${m.prueba ? " (test department)" : ""}`,
          clase === "more" ? "More than predicted" : "Less than predicted",
        ]),
    );
    expect(rows).toEqual(expected);
    expect(rows).toHaveLength(gap.conteos.more + gap.conteos.less);
    expect(rows[0]).toEqual(["San Martín Jilotepeque", "Chimaltenango", "More than predicted"]);
    expect(rows.at(-1)).toEqual(["El Estor", "Izabal", "Less than predicted"]);
    expect(rows.filter((r) => r[2] === "More than predicted")).toHaveLength(15);
    expect(rows.filter((r) => r[2] === "Less than predicted")).toHaveLength(10);
  });

  it("says under the table what the level means and what the names are not", () => {
    const { container } = render(<FigureTables board={board} years={years} gap={gap} />);
    expect(container.querySelector(".map-table-note")?.textContent).toBe(
      "At the 90% level, a gap's 90% interval leaves out zero. The marked places are places to look at, not findings. Chance alone would mark about as many, and the model is not exact enough to tell if any are real. The places with less in Alta Verapaz count as one department-wide difference, not several. The 65 municipalities of the four test departments were opened earlier in the study, so they are not a fresh test. Computed after the comparison of models. The model missed its calibration limits: a slope of 1 matches what was observed, and its slope is 0.70 (limits 0.8 to 1.2). That stays the answer; with the map's neighbours drawn again (computed after) the model is within the limits in 4 of 4 runs and still beats the baseline in none (0.20 points, −0.13 to 0.52). The runs share most of their data, so this is close to one result. The redrawn version's whole gain over the published one comes from one of the 18 rounds, each with one department left out; over the other 17 together it is slightly worse. A decision written down before any prediction counts neighbours as the published map does, though the rule itself does not say which way to count. The published model's 90% intervals covered 88.3% of the municipalities used to build it and 100% of the 63 test municipalities whose count is shown; they leave out sampling noise. The intervals are in the gap table.",
    );
    const file = "reports/gap_map.csv";
    expect(container.querySelector(".map-table-note a")?.getAttribute("href")).toBe(`${PROJECT}/${file}`);
    const columns = readFileSync(resolve(process.cwd(), "..", file), "utf8").split("\n")[0]?.split(",");
    expect(columns).toEqual(expect.arrayContaining(["brecha_lo", "brecha_hi"]));
  });

  it("marks a test department, and leaves a hidden municipality out even if its row had a name", () => {
    const g: Gap = {
      ...gap,
      municipios: [
        { id: 1301, nombre: "Shown", clase: "more", prueba: true },
        { id: 1302, nombre: "Secret", clase: null, prueba: false },
      ],
    };
    render(<FigureTables board={board} years={years} gap={g} />);
    expect(rowsOf(NAME)).toEqual([["Shown", "Huehuetenango (test department)", "More than predicted"]]);
  });
});
