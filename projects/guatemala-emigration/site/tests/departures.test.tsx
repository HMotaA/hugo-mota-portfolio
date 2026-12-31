// Tests for site/src/board/Departures.tsx (M8, B-095): the board section in every state, with a fake fetch.
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { BLANK_ROWS, BOARD_PATH, Departures } from "../src/board/Departures";

const board = readFileSync(resolve(process.cwd(), "public/data/tablero.json"), "utf8");
const ECOLOGICAL = "These are municipal patterns, not facts about any person or household.";

/** Replaces the global fetch with one that answers each call with the next of `answers` (the last one repeats). */
function stubFetch(...answers: { status: number; body?: string }[]) {
  const urls: string[] = [];
  vi.stubGlobal(
    "fetch",
    vi.fn((url: string) => {
      const a = answers[Math.min(urls.length, answers.length - 1)] ?? { status: 404 };
      urls.push(url);
      return Promise.resolve(new Response(a.body ?? "", { status: a.status }));
    }),
  );
  return urls;
}

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

describe("Departures", () => {
  it("reads data/tablero.json from the base path", async () => {
    const urls = stubFetch({ status: 200, body: board });
    render(<Departures base="/base/" />);
    await screen.findByRole("table");
    expect(BOARD_PATH).toBe("data/tablero.json");
    expect(urls).toEqual(["/base/data/tablero.json"]);
  });

  it("is a labelled section with the heading Departures and the ecological sentence in every state", async () => {
    stubFetch({ status: 404 });
    const { container } = render(<Departures base="/" />);
    expect(screen.getByRole("region", { name: "Departures" }).id).toBe("board");
    expect(container.querySelector("section")?.className).toBe("departures");
    expect(screen.getByText(ECOLOGICAL).className).toBe("ecological");
    await screen.findByText("No departures loaded.");
    expect(screen.getByText(ECOLOGICAL)).toBeTruthy();
  });

  it("shows a blank board of 22 rows and a status line while loading", () => {
    vi.stubGlobal("fetch", vi.fn(() => new Promise<Response>(() => undefined)));
    const { container } = render(<Departures base="/" />);
    expect(screen.getByText("Loading departures")).toBeTruthy();
    expect(screen.getByRole("status").textContent).toBe("");
    const blank = container.querySelector(".board-blank");
    expect(blank?.getAttribute("aria-hidden")).toBe("true");
    expect(blank?.querySelectorAll(".board-blank-row")).toHaveLength(BLANK_ROWS);
    expect(BLANK_ROWS).toBe(22);
    expect(screen.queryByRole("table")).toBeNull();
  });

  it("shows the board, the national line and no status once loaded", async () => {
    stubFetch({ status: 200, body: board });
    const { container } = render(<Departures base="/" />);
    await screen.findByRole("table");
    expect(container.querySelectorAll("tbody tr")).toHaveLength(22);
    expect(container.querySelector(".board-national")?.textContent).toBe(
      "All published municipalities: 4.03% of households (129,614 of 3,213,140). Each department's share also covers only its published municipalities. Near means within 1 percentage point of 4.03%. " +
        "Probably too low: households that left whole and emigrants with no declared year are not counted.",
    );
    expect(screen.queryByText("Loading departures")).toBeNull();
    expect(screen.getByRole("status").textContent).toBe("");
    expect(container.querySelector(".board-blank")).toBeNull();
  });

  it("says no departures loaded and links the repository when the file is missing", async () => {
    stubFetch({ status: 404 });
    const { container } = render(<Departures base="/" />);
    await screen.findByText("No departures loaded.");
    expect(container.querySelector(".board-empty")?.className).toBe("board-blank board-empty");
    expect(screen.getByRole("link", { name: "project repository" }).getAttribute("href")).toBe(
      "https://github.com/HMotaA/hugo-mota-portfolio",
    );
    expect(screen.queryByRole("table")).toBeNull();
    expect(screen.queryByRole("alert")).toBeNull();
  });

  it("shows one sentence and a retry on a failure, and the retry loads the board", async () => {
    const urls = stubFetch({ status: 500 }, { status: 200, body: board });
    render(<Departures base="/" />);
    const alert = await screen.findByRole("alert");
    expect(alert.querySelector("p")?.textContent).toBe("The board data did not load.");
    fireEvent.click(screen.getByRole("button", { name: "Retry" }));
    await screen.findByRole("table");
    expect(screen.queryByRole("alert")).toBeNull();
    expect(urls).toHaveLength(2);
  });
});
