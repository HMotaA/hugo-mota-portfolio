// Tests for site/src/board/DepartureBoard.tsx (M8, B-094), on the committed data/tablero.json.
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { cleanup, render, screen, within } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";
import { boardRows, DepartureBoard, formatRate, nationalLine, ROW_DELAY_MS, STATUS_WORDS } from "../src/board/DepartureBoard";
import type { Board } from "../src/data/types";

const board = JSON.parse(readFileSync(resolve(process.cwd(), "public/data/tablero.json"), "utf8")) as Board;

afterEach(() => cleanup());

describe("formatRate", () => {
  it("prints two decimals and a percent sign", () => {
    expect(formatRate(11.28)).toBe("11.28%");
    expect(formatRate(0.73)).toBe("0.73%");
    expect(formatRate(4)).toBe("4.00%");
    expect(formatRate(4.1)).toBe("4.10%");
  });
});

describe("boardRows", () => {
  it("sorts the 22 departments by share, highest first, without changing the board", () => {
    const before = board.departamentos.map((d) => d.id);
    const rows = boardRows(board);
    expect(rows).toHaveLength(22);
    expect(rows[0]?.nombre).toBe("Huehuetenango");
    expect(rows[21]?.nombre).toBe("Sacatepéquez");
    for (let i = 1; i < rows.length; i += 1) {
      expect((rows[i - 1]?.porcentaje ?? 0) >= (rows[i]?.porcentaje ?? 0)).toBe(true);
    }
    expect(board.departamentos.map((d) => d.id)).toEqual(before);
  });

  it("breaks ties by name and works on rows given in reverse", () => {
    const row = { hogares: 10, hogares_emigrante: 1, estado: "near" as const, banda: 1 };
    const b: Board = {
      ...board,
      departamentos: [
        { ...row, id: 1, nombre: "Zacapa", porcentaje: 2 },
        { ...row, id: 2, nombre: "Escuintla", porcentaje: 2 },
        { ...row, id: 3, nombre: "Petén", porcentaje: 1 },
        { ...row, id: 4, nombre: "Jalapa", porcentaje: 3 },
      ],
    };
    expect(boardRows(b).map((r) => r.id)).toEqual([4, 2, 1, 3]);
  });
});

describe("nationalLine", () => {
  it("states the national rate, its base, the near rule and why it is probably too low", () => {
    expect(nationalLine(board)).toBe(
      "All published municipalities: 4.03% of households (129,614 of 3,213,140). Each department's share also covers only its published municipalities. Near means within 1 percentage point of 4.03%. " +
        "Probably too low: households that left whole and emigrants with no declared year are not counted.",
    );
  });
});

describe("DepartureBoard", () => {
  it("is a captioned table with four column headers", () => {
    render(<DepartureBoard board={board} />);
    const table = screen.getByRole("table", { name: "Departures: households with someone who left in 2008 to 2018 and was still abroad, by department" });
    expect(within(table).getAllByRole("columnheader").map((h) => h.textContent)).toEqual([
      "Department",
      "Households (%)",
      "With someone who left",
      "vs 4.03%",
    ]);
  });

  it("prints one row per department in board order, every value from the file", () => {
    const { container } = render(<DepartureBoard board={board} />);
    const rows = [...container.querySelectorAll("tbody tr")];
    expect(rows).toHaveLength(22);
    expect([...(rows[0]?.children ?? [])].map((c) => c.textContent)).toEqual([
      "Huehuetenango",
      "11.28%",
      "25,487 households",
      "Above",
    ]);
    expect([...(rows[21]?.children ?? [])].map((c) => c.textContent)).toEqual([
      "Sacatepéquez",
      "0.73%",
      "464 households",
      "Below",
    ]);
    boardRows(board).forEach((r, i) => {
      const cells = [...(rows[i]?.children ?? [])];
      expect(cells[0]?.tagName).toBe("TH");
      expect(cells[0]?.getAttribute("scope")).toBe("row");
      expect(cells[0]?.textContent).toBe(r.nombre === "Guatemala" ? "Guatemala (department)" : r.nombre);
      expect(cells[1]?.textContent).toBe(formatRate(r.porcentaje));
      expect(cells[3]?.textContent).toBe(STATUS_WORDS[r.estado]);
    });
  });

  it("counts 8 above, 6 near and 8 below", () => {
    const { container } = render(<DepartureBoard board={board} />);
    const words = [...container.querySelectorAll("tbody tr td:last-child")].map((c) => c.textContent);
    expect(words.filter((w) => w === "Above")).toHaveLength(8);
    expect(words.filter((w) => w === "Near")).toHaveLength(6);
    expect(words.filter((w) => w === "Below")).toHaveLength(8);
  });

  it("marks the count column so phones can hide it, and staggers each row's flip", () => {
    const { container } = render(<DepartureBoard board={board} />);
    expect(container.querySelector("table")?.className).toBe("board");
    expect(container.querySelectorAll("th.board-count")).toHaveLength(1);
    expect(container.querySelectorAll("td.board-count")).toHaveLength(22);
    const rows = [...container.querySelectorAll<HTMLElement>("tbody tr")];
    expect(rows.every((r) => r.className === "board-row")).toBe(true);
    expect(rows[0]?.style.animationDelay).toBe("0ms");
    expect(rows[3]?.style.animationDelay).toBe(`${3 * ROW_DELAY_MS}ms`);
    expect(ROW_DELAY_MS).toBe(40);
  });
});
