import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { MemoryRouter, useLocation } from "react-router";
import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";
import engineJson from "../public/data/v1/engine.json";
import galaxyJson from "../public/data/v1/galaxy.json";
import metaJson from "../public/data/v1/meta.json";
import typesJson from "../public/data/v1/types.json";
import { nextSeed } from "../src/app/seed";
import story from "../src/content/story.json";
import { fanData, verdictText } from "../src/chapters/fan";
import { riverRows } from "../src/chapters/rivers";
import Try from "../src/chapters/Try";
import Why from "../src/chapters/Why";
import { resetEngineData } from "../src/data/engineData";
import { resetPersonaData } from "../src/data/personaData";
import type { EngineDoc, TypesDoc } from "../src/data/schema-types";
import { resetTypesData } from "../src/data/typesData";
import { resetSiteData } from "../src/data/useSiteData";
import { runEngine } from "../src/engine/run";
import { labelFor } from "../src/engine/summary";

const doc = engineJson as unknown as EngineDoc;
const types = (typesJson as TypesDoc).types;
const nameOf = (id: number) => types.find((t) => t.type_id === id)?.name ?? "";
/** The type with the highest real yes-rate (lowest id on a tie): what the pages show without ?type=. */
const topType = [...types].sort((a, b) => b.yes_rate - a.yes_rate || a.type_id - b.type_id)[0]?.type_id ?? 0;
const files: Record<string, unknown> = { galaxy: galaxyJson, types: typesJson, meta: metaJson, engine: engineJson };

let failEngine = false;
let asked: string[] = [];
let reduce = false;

beforeEach(() => {
  failEngine = false;
  reduce = false;
  asked = [];
  resetSiteData();
  resetTypesData();
  resetEngineData();
  resetPersonaData();
  vi.stubGlobal(
    "fetch",
    vi.fn(async (url: string) => {
      asked.push(url);
      const name = url.replace("/data/v1/", "").replace(".json", "");
      if (name === "engine" && failEngine) return { ok: false, status: 500, json: async () => null };
      return { ok: true, status: 200, json: async () => files[name] };
    }),
  );
  vi.stubGlobal("matchMedia", (query: string) => ({ matches: reduce && query.includes("reduce") }));
  vi.spyOn(HTMLCanvasElement.prototype, "getContext").mockReturnValue(null);
});

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
});

function page(Page: () => React.JSX.Element, entry: string) {
  const where = { search: "" };
  const Probe = () => {
    where.search = useLocation().search;
    return null;
  };
  render(
    <MemoryRouter initialEntries={[entry]}>
      <Page />
      <Probe />
    </MemoryRouter>,
  );
  return where;
}

describe("chapter 4, the rivers", () => {
  test("heading with the Synthetic badge, the method caveat, and the chosen type's rivers", async () => {
    page(Why, "/why?type=3");
    const h1 = screen.getByRole("heading", { level: 1 });
    expect(h1.textContent).toBe("App push or SMS reaches at least 8 of 10 types ◇ Synthetic");
    expect(h1.querySelector(".chip.syn")).not.toBeNull();
    await screen.findByRole("list");
    const lede = document.querySelector(".lede")?.textContent ?? "";
    expect(lede.startsWith(`${story.headlineScope["4"]} ${nameOf(3)}: out of 100 contacted`)).toBe(true);
    expect(lede).toContain("show the method, not real behaviour");
    const expected = riverRows(runEngine(doc, doc.constants.seed), doc, 2);
    const shown = Array.from(document.querySelectorAll(".river .rnum")).map((e) => e.textContent);
    expect(shown).toEqual(expected.map((r) => `${r.yes.toFixed(1)}%`));
    expect(document.querySelector(".rivers")?.getAttribute("data-type")).toBe("3");
    expect(screen.getByText(/not real\s+campaigns\. What AI personas said to this offer, and why some refused, is in chapter 3\./)).toBeTruthy();
    // M7 A2 copy sweep: the caveat sits on the chart, as its caption
    const caption = document.querySelector("figure.riversfig > figcaption")?.textContent ?? "";
    expect(caption).toContain("don't match the real yes-rates in chapter 2");
    expect(caption).toContain("Compare the channels with each other");
    expect(document.querySelector("figure.riversfig .rivers")).not.toBeNull();
    expect(lede).toContain("the bars below");
    expect(screen.getByText(/follows the simulator's stated rules \(chapter 7\), not real\s+campaigns/)).toBeTruthy();
    expect(screen.getByText(/chapter 5 shows them one by one/)).toBeTruthy();
  });

  test("without ?type= it shows the type that says yes most often, and says so", async () => {
    page(Why, "/why");
    await screen.findByRole("list");
    const lede = document.querySelector(".lede")?.textContent ?? "";
    expect(lede.startsWith(`${story.headlineScope["4"]} ${nameOf(topType)} (the type that says yes most often; pick another below)`)).toBe(true);
    expect((screen.getByRole("combobox", { name: "Type" }) as HTMLSelectElement).value).toBe(String(topType));
  });

  test("picking a type writes ?type= and redraws the rivers", async () => {
    const where = page(Why, "/why?type=3");
    await screen.findByRole("list");
    fireEvent.change(screen.getByRole("combobox", { name: "Type" }), { target: { value: "7" } });
    expect(where.search).toBe("?type=7");
    const expected = riverRows(runEngine(doc, doc.constants.seed), doc, 6);
    await waitFor(() =>
      expect(Array.from(document.querySelectorAll(".river .rnum")).map((e) => e.textContent)).toEqual(
        expected.map((r) => `${r.yes.toFixed(1)}%`),
      ),
    );
  });

  test("a failed engine load says so", async () => {
    failEngine = true;
    page(Why, "/why?type=3");
    expect(await screen.findByText("The data could not load: /data/v1/engine.json: HTTP 500")).toBeTruthy();
  });

  test("loads types.json, engine.json and persona.json (its refusal summary) only, never the galaxy", async () => {
    page(Why, "/why?type=3");
    await screen.findByRole("list");
    expect(asked.sort()).toEqual(["/data/v1/engine.json", "/data/v1/persona.json", "/data/v1/types.json"]);
  });

  test("a loading note until the engine arrives, and no hand-off yet (it would shift the page)", async () => {
    page(Why, "/why?type=3");
    expect(screen.getByText("Loading the engine…")).toBeTruthy();
    expect(screen.queryByRole("navigation", { name: "Next chapter" })).toBeNull();
    expect(await screen.findByRole("navigation", { name: "Next chapter" })).toBeTruthy();
  });
});

describe("chapter 5, the 200 futures", () => {
  const verdictFor = (seed: number, type: number) => `${verdictText(fanData(runEngine(doc, seed), doc, type - 1), nameOf(type))}.`;

  test("M6c: the label thresholds are stated in the same counts as the verdict (whole sentence)", async () => {
    page(Try, "/try?type=3&seed=42");
    const lede = (await screen.findByText(/The label says how often/)).textContent?.replace(/\s+/g, " ");
    expect(lede).toContain(
      "The label says how often the leading channel stays within 1 point of the best: Robust (160 of 200 futures or more), Leaning (100 to 159), Depends on assumptions (under 100).",
    );
  });

  test("M6c: the verdict says the exact count, so its number never contradicts its label (type 5: 159 of 200 is Leaning)", () => {
    const fan = fanData(runEngine(doc, doc.constants.seed), doc, 4);
    expect(verdictText(fan, nameOf(5))).toBe("App push leads for Missing-data group: within 1 point of the best in 159 of 200 futures (Leaning)");
    for (let t = 0; t < 10; t++) {
      const v = verdictText(fanData(runEngine(doc, doc.constants.seed), doc, t), nameOf(t + 1));
      const m = v.match(/in (\d+) of 200 futures \((Robust|Leaning|Depends on assumptions)\)/);
      expect(m, v).not.toBeNull();
      const share = Number(m?.[1]) / 200;
      expect(m?.[2]).toBe(share >= doc.constants.robust ? "Robust" : share >= doc.constants.leaning ? "Leaning" : "Depends on assumptions");
    }
  });

  test("heading with the Synthetic badge; the offer in words; the builder and whom to call, named", async () => {
    page(Try, "/try?type=3&seed=42");
    const h1 = screen.getByRole("heading", { level: 1 });
    expect(h1.textContent).toBe("200 futures show whether one channel leads ◇ Synthetic");
    expect(screen.getByText(/One offer \(a plain 3-month offer at 2%, sent after payday\), four channels/)).toBeTruthy();
    expect(screen.getByText(/Change\s+the offer below the chart\./)).toBeTruthy();
    await screen.findByRole("img");
  });

  test("the verdict and the chart for ?type= and ?seed=", async () => {
    page(Try, "/try?type=3&seed=42");
    const canvas = await screen.findByRole("img");
    expect(canvas.getAttribute("aria-label")).toBe(
      `200 possible futures of the acceptance rate on each channel for ${nameOf(3)}. The table below gives the numbers.`,
    );
    expect(document.querySelector(".verdict")?.textContent).toBe(verdictFor(42, 3));
    expect(document.querySelector(".verdict")?.getAttribute("aria-live")).toBe("polite");
    expect(screen.getByText(/Futures from seed 42/)).toBeTruthy();
  });

  test("the table gives median, middle 80%, share within 1 point and label per channel", async () => {
    page(Try, "/try?type=3&seed=42");
    const table = await screen.findByRole("table");
    const fan = fanData(runEngine(doc, 42), doc, 2);
    expect(within(table).getAllByRole("columnheader").map((h) => h.textContent)).toEqual([
      "Channel", "Median", "Middle 80%", "Within 1 point of the best", "Label",
    ]);
    const body = within(table).getAllByRole("row").slice(1).map((r) => Array.from(r.children).map((c) => c.textContent));
    expect(body).toEqual(
      fan.rows.map((row) => [
        row.label,
        `${row.median.toFixed(1)}%`,
        `${row.p10.toFixed(1)}–${row.p90.toFixed(1)}%`,
        `${Math.round(row.pWithin * fan.n)} of ${fan.n}`,
        labelFor(row.pWithin, doc.constants),
      ]),
    );
  });

  test("Run again moves to the next seed, keeps the type, and redraws", async () => {
    const where = page(Try, "/try?type=3&seed=42");
    await screen.findByRole("img");
    fireEvent.click(screen.getByRole("button", { name: "Run again" }));
    const next = nextSeed(42);
    expect(where.search).toBe(`?type=3&seed=${next}`);
    await waitFor(() => expect(document.querySelector(".verdict")?.textContent).toBe(verdictFor(next, 3)));
    expect(screen.getByText(new RegExp(`Futures from seed ${next}`))).toBeTruthy();
  });

  test("without ?seed= the engine's own seed; without ?type= the top type", async () => {
    page(Try, "/try");
    await screen.findByRole("img");
    expect(document.querySelector(".verdict")?.textContent).toBe(verdictFor(doc.constants.seed, topType));
  });

  test("loads types.json and engine.json only, never the galaxy", async () => {
    page(Try, "/try?type=3&seed=42");
    await screen.findByRole("img");
    expect(asked.sort()).toEqual(["/data/v1/engine.json", "/data/v1/types.json"]);
  });

  test("Run again waits for the engine, and so does the hand-off", async () => {
    page(Try, "/try?type=3");
    expect(screen.queryByRole("navigation", { name: "Next chapter" })).toBeNull();
    expect((screen.getByRole("button", { name: "Run again" }) as HTMLButtonElement).disabled).toBe(true);
    expect(screen.getByText("Loading the engine…")).toBeTruthy();
    expect(await screen.findByRole("navigation", { name: "Next chapter" })).toBeTruthy();
  });

  test("a failed engine load says so", async () => {
    failEngine = true;
    page(Try, "/try?type=3");
    expect(await screen.findByText("The data could not load: /data/v1/engine.json: HTTP 500")).toBeTruthy();
  });
});
