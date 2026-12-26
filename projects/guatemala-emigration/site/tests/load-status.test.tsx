// Tests for site/src/data/LoadStatus.tsx (M9): what a retry announces and where it puts the focus.
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { Departures } from "../src/board/Departures";
import { LoadStatus, MISSING } from "../src/data/LoadStatus";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

describe("LoadStatus", () => {
  it("says nothing on a first load, whatever its outcome", () => {
    for (const status of ["loading", "ready", "empty", "error"] as const) {
      render(<LoadStatus status={status} retried={false} what="Map" />);
      expect(screen.getByRole("status").textContent).toBe("");
      cleanup();
    }
  });

  it("after a retry says what loaded or that it is missing, and leaves loading and errors silent", () => {
    const said = (["loading", "ready", "empty", "error"] as const).map((status) => {
      render(<LoadStatus status={status} retried what="Map" />);
      const text = screen.getByRole("status").textContent;
      cleanup();
      return text;
    });
    expect(said).toEqual(["", "Map loaded", MISSING, ""]);
  });
});

describe("Retry", () => {
  it("focuses the heading at once and keeps the same status element, also when the retry fails again", async () => {
    vi.stubGlobal("fetch", vi.fn(() => Promise.resolve(new Response("", { status: 500 }))));
    render(<Departures base="/" />);
    const button = await screen.findByRole("button", { name: "Retry" });
    const status = screen.getByRole("status");
    button.focus();
    fireEvent.click(button);
    const heading = screen.getByRole("heading", { level: 2, name: "Departures" });
    expect(document.activeElement).toBe(heading);
    expect(heading.tabIndex).toBe(-1);
    await screen.findByRole("alert");
    expect(screen.getByRole("status")).toBe(status);
    expect(status.textContent).toBe("");
    expect(document.activeElement).toBe(heading);
  });
});
