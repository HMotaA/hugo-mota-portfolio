// Tests for site/src/map/MapStage.tsx and site/src/data/types.ts (M8, B-081), on the committed data and topology.
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { cleanup, render } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";
import type { Board, Gap, Years } from "../src/data/types";
import { parseTopology, RAIL_X } from "../src/map/geometry";
import { GAP_FILL, GAP_STEP, HATCH, MapStage, railLabel, stageTitle } from "../src/map/MapStage";

afterEach(cleanup);

const read = (p: string): unknown => JSON.parse(readFileSync(resolve(process.cwd(), p), "utf8"));
const shapes = parseTopology(read("public/geo/muni2002.topo.json"));
const board = read("public/data/tablero.json") as Board;
const years = read("public/data/anios.json") as Years;

const stage = (step: number) => render(<MapStage shapes={shapes} board={board} years={years} step={step} />).container;
const fillOf = (c: HTMLElement, dept: number) =>
  c.querySelector(`path.map-department[data-dept="${dept}"]`)?.getAttribute("fill");

describe("railLabel and stageTitle", () => {
  it("marks the last year as partial and names the undeclared bin", () => {
    expect(railLabel("2008", "2018")).toBe("2008");
    expect(railLabel("2018", "2018")).toBe("2018*");
    expect(railLabel("no_declarado", "2018")).toBe("No year");
  });

  it("adds the lines to the title from step 2", () => {
    expect(stageTitle(1)).toBe("Share of households with someone who left in 2008 to 2018 and was still abroad, by department");
    expect(stageTitle(2)).toBe(
      "Share of households with someone who left in 2008 to 2018 and was still abroad, by department, and emigrants by year of leaving",
    );
  });
});

describe("MapStage", () => {
  it("is one labelled image with 22 departments and 2 lakes", () => {
    const c = stage(1);
    const svg = c.querySelector("svg");
    expect(svg?.getAttribute("role")).toBe("img");
    expect(svg?.getAttribute("viewBox")).toBe("0 0 1000 640");
    expect(c.querySelector("#map-title")?.textContent).toBe(stageTitle(1));
    expect(c.querySelectorAll("path.map-department")).toHaveLength(22);
    expect(c.querySelectorAll(".map-lakes path")).toHaveLength(2);
  });

  it("shows outlines only before step 1", () => {
    const c = stage(0);
    for (const p of c.querySelectorAll("path.map-department")) expect(p.getAttribute("fill")).toBe("var(--surface-3)");
    expect(c.querySelector(".map-flights")).toBeNull();
  });

  it("fills each department with its band's token at step 1, and draws no lines yet", () => {
    const c = stage(1);
    for (const d of board.departamentos) expect(fillOf(c, d.id)).toBe(`var(--data-seq-${d.banda})`);
    expect(fillOf(c, 13)).toBe("var(--data-seq-5)");
    expect(fillOf(c, 3)).toBe("var(--data-seq-1)");
    expect(c.querySelector(".map-flights")).toBeNull();
    expect(c.querySelector(".map-rail")).toBeNull();
  });

  it("names each department with its share in a tooltip title", () => {
    const c = stage(1);
    const t = c.querySelector('path.map-department[data-dept="13"] > title');
    expect(t?.textContent).toBe("Huehuetenango, 11.28% of households");
    expect(c.querySelector('path.map-department[data-dept="3"] > title')?.textContent).toBe(
      "Sacatepéquez, 0.73% of households",
    );
  });

  it("draws one line per shown cell from step 2, ending on the rail, hidden from screen readers", () => {
    const c = stage(2);
    const shown = years.departamentos.flatMap((d) => d.conteos.filter((v) => v !== null && v > 0));
    const lines = c.querySelectorAll("path.map-flight");
    expect(lines).toHaveLength(shown.length);
    expect(c.querySelector(".map-flights")?.getAttribute("aria-hidden")).toBe("true");
    for (const l of lines) expect(l.getAttribute("d")).toContain(` ${RAIL_X},`);
  });

  it("gives the widest line to the largest cell, Huehuetenango in 2016", () => {
    const c = stage(2);
    const widths = [...c.querySelectorAll("path.map-flight")].map((l) => ({
      dept: l.getAttribute("data-dept"),
      anio: l.getAttribute("data-anio"),
      w: Number(l.getAttribute("stroke-width")),
    }));
    const top = widths.reduce((a, b) => (b.w > a.w ? b : a));
    expect(top).toEqual({ dept: "13", anio: "2016", w: 14 });
  });

  it("sets the rail labels at 20 units, in the data font", () => {
    const rail = stage(2).querySelector(".map-rail");
    expect(rail?.getAttribute("font-size")).toBe("20");
    expect(rail?.getAttribute("font-family")).toBe("var(--font-data-family)");
  });

  it("labels the 12 rail slots in order from step 2", () => {
    const labels = [...stage(2).querySelectorAll("text.map-rail-label")].map((t) => t.textContent);
    expect(labels).toEqual([
      "2008",
      "2009",
      "2010",
      "2011",
      "2012",
      "2013",
      "2014",
      "2015",
      "2016",
      "2017",
      "2018*",
      "No year",
    ]);
  });

  it("lands each year on its own rail slot, top to bottom", () => {
    const c = stage(2);
    const end = (anio: string) =>
      c.querySelector(`path.map-flight[data-dept="13"][data-anio="${anio}"]`)?.getAttribute("d")?.split(" ").at(-1);
    expect(end("2008")).toBe("820,16.0");
    expect(end("no_declarado")).toBe("820,624.0");
  });

  it("draws no line for a hidden or zero cell", () => {
    const y: Years = {
      ...years,
      departamentos: years.departamentos.map((d) =>
        d.id === 13 ? { id: 13, conteos: d.conteos.map((v, i) => (i === 0 ? null : i === 1 ? 0 : v)) } : d,
      ),
    };
    const c = render(<MapStage shapes={shapes} board={board} years={y} step={2} />).container;
    expect(c.querySelector('path.map-flight[data-dept="13"][data-anio="2008"]')).toBeNull();
    expect(c.querySelector('path.map-flight[data-dept="13"][data-anio="2009"]')).toBeNull();
    expect(c.querySelector('path.map-flight[data-dept="13"][data-anio="2010"]')).not.toBeNull();
  });

  it("writes every share with two decimals", () => {
    const b: Board = {
      ...board,
      departamentos: board.departamentos.map((d) => (d.id === 13 ? { ...d, porcentaje: 4.1 } : d)),
    };
    const c = render(<MapStage shapes={shapes} board={b} years={years} step={1} />).container;
    expect(c.querySelector('path.map-department[data-dept="13"] > title')?.textContent).toBe(
      "Huehuetenango, 4.10% of households",
    );
  });
});

describe("MapStage line order", () => {
  it("draws thin lines first, so the thick ones sit on top", () => {
    const c = render(<MapStage shapes={shapes} board={board} years={years} step={2} />).container;
    const w = [...c.querySelectorAll("path.map-flight")].map((l) => Number(l.getAttribute("stroke-width")));
    expect(w).toEqual([...w].sort((a, b) => a - b));
  });
});

describe("MapStage gap step", () => {
  const gap = read("public/data/brecha.json") as Gap;
  const at = (step: number, g: Gap | null = gap) =>
    render(<MapStage shapes={shapes} board={board} years={years} step={step} gap={g} />).container;

  it("maps each class to its diverging token and hides nothing else", () => {
    expect(GAP_STEP).toBe(5);
    expect(GAP_FILL).toEqual({ more: "var(--data-div-3)", less: "var(--data-div-1)", none: "var(--surface-3)" });
    expect(HATCH).toBe("url(#map-hatch)");
  });

  it("draws the 331 municipalities by class at step 5, hatched where suppressed", () => {
    const c = at(5);
    const munis = [...c.querySelectorAll("path.map-municipality")];
    expect(munis).toHaveLength(331);
    const byClass = (k: string) => munis.filter((m) => m.getAttribute("data-clase") === k);
    expect(byClass("more")).toHaveLength(15);
    expect(byClass("less")).toHaveLength(10);
    expect(byClass("none")).toHaveLength(289);
    expect(byClass("hidden")).toHaveLength(17);
    for (const m of byClass("hidden")) expect(m.getAttribute("fill")).toBe(HATCH);
    for (const k of ["more", "less", "none"] as const)
      for (const m of byClass(k)) expect(m.getAttribute("fill")).toBe(GAP_FILL[k]);
    expect(c.querySelector("pattern#map-hatch")).not.toBeNull();
  });

  it("keeps the departments as outlines on top and drops the lines and rail", () => {
    const c = at(5);
    for (const d of c.querySelectorAll("path.map-department")) {
      expect(d.getAttribute("fill")).toBe("none");
      expect(d.getAttribute("stroke")).toBe("var(--ink)");
    }
    const order = [...(c.querySelector("svg")?.children ?? [])].map((e) => e.getAttribute("class") ?? e.tagName);
    expect(order.indexOf("map-municipalities")).toBeLessThan(order.indexOf("map-departments"));
    expect(c.querySelector(".map-flights")).toBeNull();
    expect(c.querySelector(".map-rail")).toBeNull();
    expect(c.querySelector("#map-title")?.textContent).toBe(stageTitle(5));
    expect(stageTitle(5)).toBe("Municipalities with more or less emigration than their 2002 conditions predicted");
  });

  it("shows no municipalities before step 5, or at step 5 without gap data", () => {
    expect(at(4).querySelector(".map-municipalities")).toBeNull();
    const c = at(5, null);
    expect(c.querySelector(".map-municipalities")).toBeNull();
    expect(c.querySelector('path.map-department[data-dept="13"]')?.getAttribute("fill")).toBe("var(--data-seq-5)");
  });
});
