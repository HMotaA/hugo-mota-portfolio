// Tests for site/src/map/ScrollMap.tsx (M8, B-084): every state, the step that follows the paragraph in view, the
// table toggle and the ecological sentence, with the committed files served by a fake fetch.
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { act, cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { backToStep, ECOLOGICAL, pickStep, REPO, ScrollMap } from "../src/map/ScrollMap";
import { DATA_PATHS } from "../src/map/useMapData";

const files: Record<string, string> = Object.fromEntries(
  Object.values(DATA_PATHS).map((p) => [p, readFileSync(resolve(process.cwd(), "public", p), "utf8")]),
);

function serve(over: Record<string, number> = {}, reject = false, bodies: Record<string, string> = {}) {
  const f = vi.fn((url: string) => {
    if (reject) return Promise.reject(new Error("down"));
    const path = url.replace(/^\/b\//, "");
    const body = bodies[path] ?? files[path] ?? "";
    return Promise.resolve(new Response(body, { status: over[path] ?? (path in files ? 200 : 404) }));
  });
  vi.stubGlobal("fetch", f);
  return f;
}

/** A fake IntersectionObserver that records its callback and observed elements. */
class FakeIO {
  static last: FakeIO | null = null;
  readonly els: Element[] = [];
  constructor(readonly cb: (e: { isIntersecting: boolean; intersectionRatio: number; target: Element }[]) => void) {
    FakeIO.last = this;
  }
  observe(el: Element) {
    this.els.push(el);
  }
  disconnect() {
    this.els.length = 0;
  }
  none() {
    const el = this.els[0];
    if (el) this.cb([{ isIntersecting: false, intersectionRatio: 0, target: el }]);
  }
  show(step: number, ratio = 0.6) {
    const el = this.els.find((e) => (e as HTMLElement).dataset.step === String(step));
    if (el) this.cb([{ isIntersecting: true, intersectionRatio: ratio, target: el }]);
  }
}

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  FakeIO.last = null;
});

describe("pickStep", () => {
  it("picks the most visible intersecting entry, or null", () => {
    expect(pickStep([])).toBeNull();
    expect(pickStep([{ isIntersecting: false, intersectionRatio: 0.9, step: 1 }])).toBeNull();
    expect(
      pickStep([
        { isIntersecting: true, intersectionRatio: 0.3, step: 1 },
        { isIntersecting: true, intersectionRatio: 0.7, step: 2 },
        { isIntersecting: false, intersectionRatio: 0.9, step: 3 },
      ]),
    ).toBe(2);
  });
});

describe("ScrollMap states", () => {
  it("shows a loading line first, then the stage, legend, five steps and the ecological sentence", async () => {
    serve();
    const { container } = render(<ScrollMap base="/b/" />);
    expect(screen.getByText("Loading the map")).toBeTruthy();
    expect(screen.getByRole("status").textContent).toBe("");
    await waitFor(() => expect(container.querySelector("svg.map-stage")).not.toBeNull());
    expect(screen.queryByText("Loading the map")).toBeNull();
    expect(screen.getByRole("status").textContent).toBe("");
    expect(screen.getByRole("heading", { level: 2 }).textContent).toBe("Where and when");
    expect(container.querySelectorAll(".map-steps > li")).toHaveLength(5);
    expect(container.querySelector(".map-legend")).not.toBeNull();
    expect(container.querySelector(".ecological")?.textContent).toBe(ECOLOGICAL);
  });

  it("explains a missing file and links to the repository, never a blank map", async () => {
    serve({ "data/anios.json": 404 });
    const { container } = render(<ScrollMap base="/b/" />);
    await waitFor(() => expect(container.querySelector(".map-message")).not.toBeNull());
    expect(container.querySelector(".map-message")?.textContent).toBe(
      "The map data is missing from this build, so the map cannot be drawn. The tables behind it are in the project repository.",
    );
    expect(screen.getByRole("link", { name: "project repository" }).getAttribute("href")).toBe(REPO);
    expect(container.querySelector("svg")).toBeNull();
    expect(container.querySelector(".ecological")?.textContent).toBe(ECOLOGICAL);
  });

  it("says the data did not load and retries", async () => {
    serve({}, true);
    render(<ScrollMap base="/b/" />);
    await waitFor(() => expect(screen.getByRole("alert").textContent).toContain("The map data did not load."));
    serve();
    fireEvent.click(screen.getByRole("button", { name: "Retry" }));
    await waitFor(() => expect(document.querySelector("svg.map-stage")).not.toBeNull());
  });
});

describe("ScrollMap steps", () => {
  it("starts at step 1 and follows the paragraph in view", async () => {
    vi.stubGlobal("IntersectionObserver", FakeIO);
    serve();
    const { container } = render(<ScrollMap base="/b/" />);
    await waitFor(() => expect(container.querySelector("svg.map-stage")).not.toBeNull());
    const current = () => container.querySelector('.map-steps > li[aria-current="step"]')?.getAttribute("data-step");
    expect(current()).toBe("1");
    expect(container.querySelector(".map-flights")).toBeNull();
    await waitFor(() => expect(FakeIO.last?.els).toHaveLength(5));
    act(() => FakeIO.last?.show(2));
    expect(current()).toBe("2");
    expect(container.querySelector(".map-flights")).not.toBeNull();
    expect(container.querySelector(".map-legend-lines")).not.toBeNull();
    act(() => FakeIO.last?.show(2, 0.1));
    act(() => FakeIO.last?.show(1));
    expect(container.querySelector(".map-flights")).toBeNull();
  });

  it("keeps the step most in view when only a less visible one reports a change", async () => {
    vi.stubGlobal("IntersectionObserver", FakeIO);
    serve();
    const { container } = render(<ScrollMap base="/b/" />);
    await waitFor(() => expect(container.querySelector("svg.map-stage")).not.toBeNull());
    const current = () => container.querySelector('.map-steps > li[aria-current="step"]')?.getAttribute("data-step");
    await waitFor(() => expect(FakeIO.last?.els).toHaveLength(5));
    act(() => FakeIO.last?.show(2, 1));
    act(() => FakeIO.last?.show(3, 0.35));
    expect(current()).toBe("2");
    act(() => FakeIO.last?.show(2, 0.3));
    expect(current()).toBe("3");
  });

  it("keeps the current step when no paragraph is in view", async () => {
    vi.stubGlobal("IntersectionObserver", FakeIO);
    serve();
    const { container } = render(<ScrollMap base="/b/" />);
    await waitFor(() => expect(container.querySelector("svg.map-stage")).not.toBeNull());
    await waitFor(() => expect(FakeIO.last?.els).toHaveLength(5));
    act(() => FakeIO.last?.show(3));
    act(() => FakeIO.last?.none());
    expect(container.querySelector('.map-steps > li[aria-current="step"]')?.getAttribute("data-step")).toBe("3");
  });

  it("keeps step 1 where the browser has no IntersectionObserver", async () => {
    vi.stubGlobal("IntersectionObserver", undefined);
    serve();
    const { container } = render(<ScrollMap base="/b/" />);
    await waitFor(() => expect(container.querySelector("svg.map-stage")).not.toBeNull());
    expect(container.querySelector('.map-steps > li[aria-current="step"]')?.getAttribute("data-step")).toBe("1");
  });
});

describe("ScrollMap table", () => {
  it("toggles the figures as five tables with captions", async () => {
    serve();
    const { container } = render(<ScrollMap base="/b/" />);
    await waitFor(() => expect(container.querySelector("svg.map-stage")).not.toBeNull());
    const button = screen.getByRole("button", { name: "Show the figures as a table" });
    expect(button.getAttribute("aria-expanded")).toBe("false");
    expect(container.querySelector("#map-table")?.hasAttribute("hidden")).toBe(true);
    fireEvent.click(button);
    expect(button.getAttribute("aria-expanded")).toBe("true");
    expect(button.textContent).toBe("Hide the figures");
    const tables = screen.getAllByRole("table");
    expect(tables).toHaveLength(5);
    const rows = [...(tables[0]?.querySelectorAll("tbody tr") ?? [])].map((r) => r.textContent);
    expect(rows).toHaveLength(22);
    expect(rows[0]).toBe("Huehuetenango11.2825,487");
    expect(rows[21]).toBe("Sacatepéquez0.73464");
    const yrs = [...(tables[1]?.querySelectorAll("tbody tr") ?? [])].map((r) => r.textContent);
    expect(yrs[0]).toBe("200813,584");
    expect(yrs[11]).toBe("Not declared12,368");
    expect(tables[3]?.querySelector("caption")?.textContent).toBe(
      "Municipalities by 2008–2018 emigration against the 2002 prediction (90% level)",
    );
    expect([...(tables[3]?.querySelectorAll("tbody tr") ?? [])].map((r) => r.textContent)).toEqual([
      "More than predicted15",
      "Less than predicted10",
      "No clear gap289",
      "Too few to publish17",
    ]);
    fireEvent.click(button);
    expect(container.querySelectorAll("table")).toHaveLength(0);
  });

  it("renders no table while closed", async () => {
    serve();
    const { container } = render(<ScrollMap base="/b/" />);
    await waitFor(() => expect(container.querySelector("svg.map-stage")).not.toBeNull());
    expect(container.querySelectorAll("table")).toHaveLength(0);
  });

  it("writes Hidden for a hidden national year, never 0", async () => {
    const y = JSON.parse(files["data/anios.json"] ?? "{}") as { nacional: (number | null)[] };
    y.nacional[1] = null;
    serve({}, false, { "data/anios.json": JSON.stringify(y) });
    const { container } = render(<ScrollMap base="/b/" />);
    await waitFor(() => expect(container.querySelector("svg.map-stage")).not.toBeNull());
    fireEvent.click(screen.getByRole("button", { name: "Show the figures as a table" }));
    const yrs = [...(screen.getAllByRole("table")[1]?.querySelectorAll("tbody tr") ?? [])].map((r) => r.textContent);
    expect(yrs[1]).toBe("2009Hidden");
  });
});

describe("ScrollMap gap step", () => {
  it("adds the fifth step and switches stage and legend to the gap map when it is in view", async () => {
    vi.stubGlobal("IntersectionObserver", FakeIO);
    serve();
    const { container } = render(<ScrollMap base="/b/" />);
    await waitFor(() => expect(container.querySelector("svg.map-stage")).not.toBeNull());
    // The observer is created in an effect after the stage renders; under load the first check can come before it.
    await waitFor(() => expect(FakeIO.last?.els).toHaveLength(5));
    const items = [...container.querySelectorAll(".map-steps > li")];
    expect(items.map((li) => li.getAttribute("data-step"))).toEqual(["1", "2", "3", "4", "5"]);
    expect(items[4]?.querySelector("h3")?.textContent).toBe("More or less than predicted");
    const io = FakeIO.last;
    const el = io?.els[4];
    if (!io || !el) throw new Error("no observer");
    act(() => io.cb([{ isIntersecting: true, intersectionRatio: 0.9, target: el }]));
    expect(container.querySelectorAll("path.map-municipality")).toHaveLength(331);
    expect(container.querySelectorAll(".map-legend-gap > li")).toHaveLength(4);
    expect(container.textContent).toContain(ECOLOGICAL);
  });
});

// keepPlace.ts calls this when the page gets another width (2027-01-01).
describe("a turned phone", () => {
  const seen = (ratio: number) => new Map([[2, { isIntersecting: ratio > 0, intersectionRatio: ratio, step: 2 }]]);
  const list = (secondTop: number) => {
    const ol = document.createElement("ol");
    ol.innerHTML = '<li data-step="1"></li><li data-step="2" aria-current="step"></li><li data-step="3"></li>';
    const back = vi.fn();
    [...ol.children].forEach((li, i) => {
      li.getBoundingClientRect = () => new DOMRect(0, secondTop + (i - 1) * 700, 300, 700);
      li.scrollIntoView = back;
    });
    return { ol, back };
  };
  it("brings back a reader whose step is no longer on the screen", () => {
    const { ol, back } = list(-900);
    backToStep(ol, seen(0.9));
    expect(back).toHaveBeenCalledExactlyOnceWith({ behavior: "instant", block: "center" });
  });
  it("starts at the heading of a step taller than the screen", () => {
    const { ol, back } = list(-900);
    (ol.children[1] as HTMLElement).getBoundingClientRect = () => new DOMRect(0, -900, 300, window.innerHeight + 1);
    backToStep(ol, seen(0.9));
    expect(back).toHaveBeenCalledExactlyOnceWith({ behavior: "instant", block: "start" });
  });
  it("moves nobody whose step is still on the screen, or who was reading something else", () => {
    const still = list(20);
    backToStep(still.ol, seen(0.9));
    expect(still.back).not.toHaveBeenCalled();
    const past = list(-900);
    backToStep(past.ol, seen(0.2));
    backToStep(past.ol, new Map());
    expect(past.back).not.toHaveBeenCalled();
  });
});
