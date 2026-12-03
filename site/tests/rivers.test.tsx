import { cleanup, render, screen, within } from "@testing-library/react";
import { afterEach, describe, expect, test } from "vitest";
import engineJson from "../public/data/v1/engine.json";
import { CHANNEL_LABEL, DISPLAY_CHANNELS, engineChannel, riverRows, riverText, type RiverRow } from "../src/chapters/rivers";
import { RiversChart } from "../src/chapters/RiversChart";
import type { EngineDoc } from "../src/data/schema-types";
import { acceptance, fanSlice, offerCount, offerIndex, type Dims } from "../src/engine/acceptance";
import { runEngine, type Run } from "../src/engine/run";

afterEach(cleanup);

const doc = engineJson as unknown as EngineDoc;

describe("offerIndex", () => {
  test("the example offer is offer 4, timing 0 (after payday, plain, 3 months, 2%)", () => {
    expect(offerIndex(doc.levels, doc.example_offer)).toEqual({ o: 4, tau: 0 });
  });

  test("every level counts with its stride: timing 8, clarity 4, lock-in 2, rate 1", () => {
    const offer = (timing: string, clarity: string, lock: number, rate: number) =>
      offerIndex(doc.levels, { timing, clarity, lock_in_months: lock, rate_pct: rate } as unknown as EngineDoc["example_offer"]);
    expect(offer("after_payday", "jargon", 3, 2)).toEqual({ o: 0, tau: 0 });
    expect(offer("after_payday", "jargon", 3, 3)).toEqual({ o: 1, tau: 0 });
    expect(offer("after_payday", "jargon", 12, 2)).toEqual({ o: 2, tau: 0 });
    expect(offer("before_payday", "jargon", 12, 3)).toEqual({ o: 11, tau: 1 });
    expect(offer("before_payday", "plain", 12, 3)).toEqual({ o: 15, tau: 1 });
  });

  test("refuses a level the engine doesn't have", () => {
    const bad = { ...doc.example_offer, rate_pct: 2.5 } as unknown as EngineDoc["example_offer"];
    expect(() => offerIndex(doc.levels, bad)).toThrow(/Unknown offer level/);
    const late = { ...doc.example_offer, timing: "never" } as unknown as EngineDoc["example_offer"];
    expect(() => offerIndex(doc.levels, late)).toThrow(/"timing":"never"/);
  });
});

describe("a run keeps its noised tables", () => {
  const run = runEngine(doc, 11, 20);

  test("R, B and S hold every future's cells, and A is built from them", () => {
    expect(run.R).toHaveLength(20 * 80);
    expect(run.B).toHaveLength(20 * 40);
    expect(run.S).toHaveLength(20 * 640);
    expect(Array.from(acceptance(run.R, run.S, run.B, run.dims))).toEqual(Array.from(run.A));
  });

  test("the noised values are probabilities", () => {
    for (const table of [run.R, run.B, run.S]) {
      expect(Math.min(...table)).toBeGreaterThan(0);
      expect(Math.max(...table)).toBeLessThan(1);
    }
  });
});

describe("display channels", () => {
  test("the story's order and names; the engine index of each", () => {
    expect(DISPLAY_CHANNELS).toEqual(["app", "sms", "email", "call"]);
    expect(DISPLAY_CHANNELS.map((c) => CHANNEL_LABEL[c])).toEqual(["App push", "SMS", "Email", "Phone call"]);
    expect(DISPLAY_CHANNELS.map((c) => engineChannel(doc, c))).toEqual([0, 3, 2, 1]);
  });

  test("refuses a document without the channel", () => {
    const other = { ...doc, levels: { ...doc.levels, channel: ["app", "call", "email", "post"] } } as unknown as EngineDoc;
    expect(() => engineChannel(other, "sms")).toThrow("No channel sms in engine.json");
  });
});

/** A hand-built run where every axis changes the values, so a wrong stride gives a wrong number. */
function handRun(): Run {
  const dims: Dims = { n: 2, T: 10, C: 4, tau: 2, k: 2, l: 2, r: 2 };
  const O = offerCount(dims);
  const R = new Float64Array(dims.n * dims.T * dims.C * dims.tau);
  const B = new Float64Array(dims.n * dims.T * dims.C);
  const S = new Float64Array(dims.n * dims.T * dims.C * O);
  for (let s = 0; s < dims.n; s++) {
    for (let t = 0; t < dims.T; t++) {
      for (let c = 0; c < dims.C; c++) {
        const sc = (s * dims.T + t) * dims.C + c;
        B[sc] = 0.01 * (c + 1) + 0.001 * t + 0.0001 * s;
        for (let tau = 0; tau < dims.tau; tau++) R[sc * dims.tau + tau] = 0.1 * (c + 1) + 0.3 * tau + 0.01 * t + 0.002 * s;
        for (let o = 0; o < O; o++) S[sc * O + o] = 0.2 + 0.05 * c + 0.001 * t + 0.0002 * s + 0.01 * o;
      }
    }
  }
  return { seed: 0, dims, A: acceptance(R, S, B, dims), R, B, S };
}

describe("riverRows", () => {
  const beforePayday = {
    ...doc,
    example_offer: { ...doc.example_offer, timing: "before_payday" },
  } as unknown as EngineDoc;

  test.each([
    ["the example offer (o 4, timing 0)", doc, 4, 0],
    ["the same offer before payday (o 12, timing 1)", beforePayday, 12, 1],
  ] as const)("hand-computed values for type index 2, in display order: %s", (_name, d, o, tau) => {
    const rows = riverRows(handRun(), d, 2);
    expect(rows.map((r) => r.channel)).toEqual(["app", "sms", "email", "call"]);
    expect(rows.map((r) => r.label)).toEqual(["App push", "SMS", "Email", "Phone call"]);
    // engine channel c (app 0, call 1, email 2, sms 3); type 2; futures s = 0, 1
    for (const [i, c] of [0, 3, 2, 1].entries()) {
      const R = [0, 1].map((s) => 0.1 * (c + 1) + 0.3 * tau + 0.02 + 0.002 * s);
      const S = [0, 1].map((s) => 0.2 + 0.05 * c + 0.002 + 0.0002 * s + 0.01 * o);
      const B = [0, 1].map((s) => 0.01 * (c + 1) + 0.002 + 0.0001 * s);
      const row = rows[i] as RiverRow;
      expect(row.opened).toBeCloseTo((100 * ((R[0] ?? 0) + (R[1] ?? 0))) / 2, 10);
      const yo = (100 * ((R[0] ?? 0) * (S[0] ?? 0) + (R[1] ?? 0) * (S[1] ?? 0))) / 2;
      const cb = (100 * ((1 - (R[0] ?? 0)) * (B[0] ?? 0) + (1 - (R[1] ?? 0)) * (B[1] ?? 0))) / 2;
      expect(row.yesAfterOpening).toBeCloseTo(yo, 10);
      expect(row.yesByCallBack).toBeCloseTo(cb, 10);
      expect(row.yes).toBeCloseTo(yo + cb, 10);
    }
  });

  test("on a real run, the yeses equal the mean acceptance of the example offer, for every type", () => {
    const run = runEngine(doc, 20251130, 50);
    const { o } = offerIndex(doc.levels, doc.example_offer);
    for (let t = 0; t < 10; t++) {
      const slice = fanSlice(run.A, run.dims, t, o);
      const rows = riverRows(run, doc, t);
      for (const row of rows) {
        const c = engineChannel(doc, row.channel);
        let mean = 0;
        for (let s = 0; s < 50; s++) mean += slice[s * 4 + c] ?? 0;
        expect(row.yes).toBeCloseTo((100 * mean) / 50, 9);
        expect(row.yesAfterOpening).toBeLessThanOrEqual(row.opened);
        expect(row.opened).toBeGreaterThan(0);
        expect(row.opened).toBeLessThan(100);
      }
    }
  });
});

const rows: RiverRow[] = [
  { channel: "app", label: "App push", opened: 41.25, yesAfterOpening: 3.4, yesByCallBack: 0.55, yes: 3.95 },
  { channel: "sms", label: "SMS", opened: 60, yesAfterOpening: 5, yesByCallBack: 1, yes: 6 },
  { channel: "email", label: "Email", opened: 22.5, yesAfterOpening: 1.04, yesByCallBack: 0.5, yes: 1.54 },
  { channel: "call", label: "Phone call", opened: 75, yesAfterOpening: 9.96, yesByCallBack: 0, yes: 9.96 },
];

describe("riverText", () => {
  test("one sentence with one decimal", () => {
    expect(riverText(rows[0] as RiverRow)).toBe(
      "App push: 41.3 in 100 open the message; 3.4 say yes after opening and 0.6 on a call-back, 4.0 in all.",
    );
  });
});

describe("the rivers chart", () => {
  test("one row per channel, in order, in the type's colour", () => {
    const { container } = render(<RiversChart rows={rows} type={6} />);
    const root = container.querySelector(".rivers");
    expect(root?.classList.contains("tc")).toBe(true);
    expect(root?.getAttribute("data-type")).toBe("6");
    const items = within(screen.getByRole("list")).getAllByRole("listitem");
    expect(items.map((li) => li.querySelector(".lab")?.textContent)).toEqual(["App push", "SMS", "Email", "Phone call"]);
    expect(items.map((li) => li.querySelector(".rnum")?.textContent)).toEqual(["4.0%", "6.0%", "1.5%", "10.0%"]);
  });

  test("each track is an image with its sentence, and its bars sized out of 100", () => {
    render(<RiversChart rows={rows} type={1} />);
    const tracks = screen.getAllByRole("img");
    expect(tracks.map((t) => t.getAttribute("aria-label"))).toEqual(rows.map(riverText));
    const first = tracks[0] as HTMLElement;
    expect((first.querySelector(".open") as HTMLElement).style.width).toBe("41.25%");
    expect((first.querySelector(".yes-open") as HTMLElement).style.width).toBe("3.4%");
    const call = first.querySelector(".yes-call") as HTMLElement;
    expect(call.style.left).toBe("3.4%");
    expect(call.style.width).toBe("0.55%");
  });

  test("a legend for the three marks, hidden from screen readers (the tracks carry the words)", () => {
    const { container } = render(<RiversChart rows={rows} type={1} />);
    const legend = container.querySelector(".legend");
    expect(legend?.getAttribute("aria-hidden")).toBe("true");
    expect(legend?.textContent).toBe("OpenedSaid yes after openingSaid yes on a call-back");
  });

  test("a header over the columns, hidden from screen readers (each track has its sentence)", () => {
    const { container } = render(<RiversChart rows={rows} type={1} />);
    const head = container.querySelector(".riverhead");
    expect(head?.getAttribute("aria-hidden")).toBe("true");
    expect(Array.from(head?.children ?? []).map((c) => c.textContent)).toEqual(["Channel", "Out of 100 contacted", "Yes"]);
    expect(head?.classList.contains("river")).toBe(true);
  });

  test("each legend entry keeps its key and its words together in one span", () => {
    const { container } = render(<RiversChart rows={rows} type={1} />);
    const entries = Array.from(container.querySelectorAll(".legend > *"));
    expect(entries.map((e) => e.tagName)).toEqual(["SPAN", "SPAN", "SPAN"]);
    expect(entries.map((e) => e.firstElementChild?.className)).toEqual(["key open", "key yes-open", "key yes-call"]);
    expect(entries.map((e) => e.textContent)).toEqual(["Opened", "Said yes after opening", "Said yes on a call-back"]);
  });

  test("the table alternative gives every number", () => {
    render(<RiversChart rows={rows} type={1} />);
    const table = screen.getByRole("table", { name: "Out of 100 contacted on each channel" });
    const header = within(table).getAllByRole("columnheader").map((h) => h.textContent);
    expect(header).toEqual(["Channel", "Opened", "Yes after opening", "Yes on a call-back", "Yes in all"]);
    const body = within(table).getAllByRole("row").slice(1);
    expect(body.map((r) => Array.from(r.children).map((c) => c.textContent))).toEqual([
      ["App push", "41.3", "3.4", "0.6", "4.0"],
      ["SMS", "60.0", "5.0", "1.0", "6.0"],
      ["Email", "22.5", "1.0", "0.5", "1.5"],
      ["Phone call", "75.0", "10.0", "0.0", "10.0"],
    ]);
  });
});
