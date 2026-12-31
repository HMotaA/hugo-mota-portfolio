// The first line under the title (M10, proposal C), against the board's own data file.
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { cleanup, render } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { App } from "../src/App";
import { LeadNumbers, leadLine } from "../src/board/LeadNumbers";
import type { Board } from "../src/data/types";

const board = JSON.parse(readFileSync(resolve(process.cwd(), "public/data/tablero.json"), "utf8")) as Board;
const source = readFileSync(resolve(process.cwd(), "src/board/LeadNumbers.tsx"), "utf8");

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

describe("the lead numbers", () => {
  it("say what the published file says, each share recomputed from its counts", () => {
    const share = (d: { hogares: number; hogares_emigrante: number }) =>
      `${((100 * d.hogares_emigrante) / d.hogares).toFixed(2)}%`;
    const top = board.departamentos.reduce((a, b) =>
      b.hogares_emigrante / b.hogares > a.hogares_emigrante / a.hogares ? b : a,
    );
    expect(render(<LeadNumbers />).container.textContent).toBe(
      `${share(top)} of households in ${top.nombre} had someone still abroad who left in 2008–2018; ` +
        `all published municipalities: ${share(board.nacional)}. Both are probably too low.`,
    );
  });

  it("follow the data: another top department, another national rate, two decimals always", () => {
    const row = { id: 1, hogares: 10, hogares_emigrante: 1, estado: "near", banda: 1 } as const;
    const other: Board = {
      ...board,
      nacional: { ...board.nacional, porcentaje: 3 },
      departamentos: [
        { ...row, nombre: "Low", porcentaje: 1.5 },
        { ...row, nombre: "High", porcentaje: 9.1 },
      ],
    };
    expect(leadLine(other)).toBe(
      "9.10% of households in High had someone still abroad who left in 2008–2018; all published municipalities: 3.00%. Both are probably too low.",
    );
    expect(leadLine({ ...other, departamentos: [] })).toBe("");
  });

  it("have no figure or department typed in the code", () => {
    expect(source).not.toMatch(/\d\s*%|\d\.\d|Huehuetenango/);
  });

  it("come first under the title, before the opening sentence, also when no data file loads", () => {
    vi.stubGlobal("fetch", vi.fn(() => Promise.resolve(new Response("", { status: 500 }))));
    const { container } = render(<App />);
    const line = container.querySelector("header > h1 + p");
    expect(line?.className).toBe("lead-numbers");
    expect(line?.textContent).toBe(leadLine(board));
    expect(line?.nextElementSibling?.className).toBe("lede");
  });
});
