// Tests for src/map/MapExplorer.tsx (M9): a department's name and share on hover, tap and keyboard focus (DESIGN.md).
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it } from "vitest";
import type { Board, Gap, Years } from "../src/data/types";
import { parseTopology } from "../src/map/geometry";
import { departmentWords, MapExplorer, nextPlace } from "../src/map/MapExplorer";

const read = (p: string): unknown => JSON.parse(readFileSync(resolve(process.cwd(), p), "utf8"));
const shapes = parseTopology(read("public/geo/muni2002.topo.json"));
const board = read("public/data/tablero.json") as Board;
const years = read("public/data/anios.json") as Years;
const gap = read("public/data/brecha.json") as Gap;

const show = (step: number) => render(<MapExplorer shapes={shapes} board={board} years={years} gap={gap} step={step} />);
const map = () => screen.getByRole("slider", { name: "Departments, highest share first" });
const callout = () => document.querySelector(".map-callout")?.textContent ?? null;
const shape = (id: number) => document.querySelector(`.map-department[data-dept="${id}"]`) as Element;

/** A pointer event of a kind of pointer, set by hand because jsdom may not carry it. */
function pointer(type: string, target: Element, pointerType: string): void {
  const e = new MouseEvent(type, { bubbles: true });
  Object.defineProperty(e, "pointerType", { value: pointerType });
  fireEvent(target, e);
}

afterEach(cleanup);

describe("MapExplorer", () => {
  beforeEach(() => void show(1));

  it("is one Tab stop that shows nothing until it is used", () => {
    expect(document.querySelectorAll("[tabindex]")).toHaveLength(1);
    expect(callout()).toBeNull();
    expect(map().getAttribute("aria-valuetext")).toBe("No department chosen");
  });

  it("starts at the highest share on focus and goes through all 22 with the arrows, each as the data has it", () => {
    fireEvent.focus(map());
    const want = [...board.departamentos].sort((a, b) => b.porcentaje - a.porcentaje);
    want.forEach((d, i) => {
      const left = `${d.porcentaje.toFixed(2)}% of households had someone who left`;
      const words = d.nombre === "Guatemala" ? `Guatemala department: ${left}` : `${d.nombre}, ${left}, 2008–2018`;
      expect(callout()).toBe(words);
      expect(map().getAttribute("aria-valuetext")).toBe(words);
      expect(map().getAttribute("aria-valuenow")).toBe(String(i + 1));
      expect(document.querySelectorAll(".map-picked")).toHaveLength(1);
      expect(document.querySelector(".map-picked")?.getAttribute("d")).toBe(shape(d.id).getAttribute("d"));
      fireEvent.keyDown(map(), { key: "ArrowRight" });
    });
    expect(callout()).toContain("Sacatepéquez, 0.73%");
    fireEvent.keyDown(map(), { key: "Home" });
    expect(callout()).toContain("Huehuetenango, 11.28%");
    fireEvent.keyDown(map(), { key: "Escape" });
    expect(callout()).toBeNull();
  });

  it("says that Guatemala's share is the department's, not the country's", () => {
    const d = board.departamentos.find((x) => x.nombre === "Guatemala");
    if (!d) throw new Error("no Guatemala department");
    expect(departmentWords(d)).toBe("Guatemala department: 1.47% of households had someone who left");
  });

  it("clears when focus leaves", () => {
    fireEvent.focus(map());
    fireEvent.blur(map());
    expect(callout()).toBeNull();
  });

  it("shows the department under the mouse and clears over the sea", () => {
    pointer("pointerover", shape(14), "mouse");
    expect(callout()).toBe("Quiché, 7.99% of households had someone who left, 2008–2018");
    pointer("pointerover", document.querySelector("svg") as Element, "mouse");
    expect(callout()).toBeNull();
  });

  it("keeps the keyboard's choice while a mouse passes over, until focus leaves or the map is clicked", () => {
    fireEvent.focus(map());
    pointer("pointerover", shape(17), "mouse");
    expect(callout()).toContain("Huehuetenango");
    pointer("pointerover", document.querySelector("svg") as Element, "mouse");
    // React reads pointerleave from pointerout.
    pointer("pointerout", map(), "mouse");
    expect(callout()).toContain("Huehuetenango");
    fireEvent.click(shape(17));
    expect(callout()).toContain("Petén");
    pointer("pointerover", shape(14), "mouse");
    expect(callout()).toContain("Quiché");
    fireEvent.blur(map());
    pointer("pointerover", shape(17), "mouse");
    expect(callout()).toContain("Petén");
  });

  it("lets the mouse read the map again after Escape", () => {
    fireEvent.focus(map());
    fireEvent.keyDown(map(), { key: "Escape" });
    expect(callout()).toBeNull();
    pointer("pointerover", shape(17), "mouse");
    expect(callout()).toContain("Petén");
  });

  it("shows the tapped department, never the first one, and clears on a tap on the sea", () => {
    // A browser's order for a tap: down, up, leave, focus, click. React reads pointerleave from pointerout.
    pointer("pointerdown", shape(3), "touch");
    pointer("pointerup", shape(3), "touch");
    pointer("pointerout", map(), "touch");
    fireEvent.focus(map());
    expect(callout()).toBeNull();
    fireEvent.click(shape(3));
    expect(callout()).toBe("Sacatepéquez, 0.73% of households had someone who left, 2008–2018");
    fireEvent.click(document.querySelector("svg") as Element);
    expect(callout()).toBeNull();
  });
});

it("at the gap map is shorter, and shows no swatch of the ramp that map's key does not have", () => {
  show(5);
  fireEvent.click(shape(16));
  expect(callout()).toBe("Alta Verapaz department: 0.92% of households had someone who left");
  expect(document.querySelector(".map-callout .map-legend-swatch")).toBeNull();
  cleanup();
  show(4);
  fireEvent.click(shape(16));
  expect(document.querySelectorAll(".map-callout .map-legend-swatch")).toHaveLength(1);
});

it("nextPlace stays inside the list and leaves other keys alone", () => {
  expect(nextPlace("ArrowDown", -1, 22)).toBe(0);
  expect(nextPlace("ArrowUp", 0, 22)).toBe(0);
  expect(nextPlace("ArrowRight", 21, 22)).toBe(21);
  expect(nextPlace("End", 0, 22)).toBe(21);
  expect(nextPlace("Tab", 3, 22)).toBeNull();
});

it("writes a share with two decimals", () => {
  const d = board.departamentos[0];
  if (d === undefined) throw new Error("no department");
  expect(departmentWords({ ...d, porcentaje: 4.1 })).toBe(`${d.nombre}, 4.10% of households had someone who left, 2008–2018`);
});
