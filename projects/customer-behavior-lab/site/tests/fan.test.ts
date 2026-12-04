import { describe, expect, test } from "vitest";
import engineJson from "../public/data/v1/engine.json";
import parity from "../fixtures/engine-parity.json";
import { fanData, fanGeometry, jitter, quantile, verdictText, type Fan } from "../src/chapters/fan";
import type { EngineDoc } from "../src/data/schema-types";
import { acceptance, type Dims } from "../src/engine/acceptance";
import { noiseTable } from "../src/engine/noise";
import { runEngine, type Run } from "../src/engine/run";

const doc = engineJson as unknown as EngineDoc;
const c = doc.constants;

/** The parity fixture's 20 futures (the same draws Python used), as a run. */
const d: Dims = { n: parity.n, T: 10, C: 4, tau: 2, k: 2, l: 2, r: 2 };
const noised = {
  R: noiseTable(parity.raw.R.p, parity.raw.R.z, doc.cells.R.n_w, c),
  B: noiseTable(parity.raw.B.p, parity.raw.B.z, doc.cells.B.n_w, c),
  S: noiseTable(parity.raw.S.p, parity.raw.S.z, doc.cells.S.n_w, c),
};
const fixtureRun: Run = { seed: 0, dims: d, A: acceptance(noised.R, noised.S, noised.B, d), ...noised };

/** Engine channel index (app 0, call 1, email 2, sms 3) of each display row (app, sms, email, call). */
const ENGINE = [0, 3, 2, 1];
const EXAMPLE_OFFER = 4;

describe("quantile (numpy's linear interpolation)", () => {
  test("small cases", () => {
    expect(quantile([1, 2, 3, 4], 0.5)).toBe(2.5);
    expect(quantile([4, 1, 3, 2], 0.1)).toBeCloseTo(1.3, 12);
    expect(quantile([4, 1, 3, 2], 0.9)).toBeCloseTo(3.7, 12);
    expect(quantile([3, 1, 2], 0)).toBe(1);
    expect(quantile([3, 1, 2], 1)).toBe(3);
    expect(quantile([7], 0.9)).toBe(7);
  });

  test("does not reorder its input", () => {
    const v = [3, 1, 2];
    quantile(v, 0.5);
    expect(v).toEqual([3, 1, 2]);
  });
});

describe("fanData against Python (parity fixture, example offer)", () => {
  test("every type: means, p_within, leader, label and equivalents equal Python's, in display order", () => {
    for (let t = 0; t < 10; t++) {
      const fan = fanData(fixtureRun, doc, t);
      const py = parity.fan[t]?.[EXAMPLE_OFFER];
      if (!py) throw new Error(`missing fixture ${t}`);
      expect(fan.rows.map((r) => r.channel)).toEqual(["app", "sms", "email", "call"]);
      expect(fan.n).toBe(20);
      fan.rows.forEach((row, i) => {
        const e = ENGINE[i] ?? 0;
        expect(row.mean).toBeCloseTo(100 * (py.mean[e] ?? 0), 9);
        expect(row.pWithin).toBe(py.p_within_all[e]);
        expect(row.values).toHaveLength(20);
      });
      expect(ENGINE[fan.leader]).toBe(py.best);
      expect(fan.label).toBe(py.label);
      expect(fan.equivalents.map((i) => ENGINE[i]).sort()).toEqual([...py.equivalent].sort());
      expect(fan.rows[fan.leader]?.pWithin).toBe(py.p_within);
    }
  });

  test("10th, 50th and 90th percentiles equal numpy.percentile on the same futures", () => {
    // From numpy.percentile(100 * A[:, t, c, offer 4], [10, 50, 90]) on the fixture, display order.
    const numpy: Record<number, number[][]> = {
      0: [[3.2871187425188224, 3.9930103615537806, 4.643484196174135], [3.058908754846453, 3.3370170694271213, 3.9201680775882175], [1.9854168499467781, 2.283046099210961, 2.622823313847595], [1.924117848483872, 2.338314236878838, 2.7279354499851114]],
      5: [[3.585876475950861, 4.143252643362803, 4.962062666304722], [3.452570840089009, 4.131872118817904, 4.649087046185516], [2.5886971347485646, 2.851697452036017, 3.1740310897453687], [2.31635182124902, 2.532064745129568, 2.8631414532926955]],
      9: [[4.909694911702071, 6.150202730855858, 7.438730265376288], [3.9326747942255205, 6.086944980499801, 7.446957883196292], [3.508569259849125, 4.628935954334296, 7.279451805570773], [2.6731124688106522, 4.196040129215402, 6.093457002691198]],
    };
    for (const [t, rows] of Object.entries(numpy)) {
      const fan = fanData(fixtureRun, doc, Number(t));
      rows.forEach(([p10, median, p90], i) => {
        const row = fan.rows[i];
        expect(row?.p10).toBeCloseTo(p10 ?? NaN, 9);
        expect(row?.median).toBeCloseTo(median ?? NaN, 9);
        expect(row?.p90).toBeCloseTo(p90 ?? NaN, 9);
      });
    }
  });

  test("values are the run's acceptance in percent, future by future; max is the axis ceiling", () => {
    const fan = fanData(fixtureRun, doc, 3);
    const O = 16;
    fan.rows.forEach((row, i) => {
      const e = ENGINE[i] ?? 0;
      row.values.forEach((v, s) => {
        expect(v).toBeCloseTo(100 * (fixtureRun.A[((s * 10 + 3) * 4 + e) * O + EXAMPLE_OFFER] ?? NaN), 12);
      });
    });
    const largest = Math.max(...fan.rows.flatMap((r) => r.values));
    expect(fan.max).toBe(Math.ceil(largest + 1));
  });

  test("a full run of 200 futures", () => {
    const fan = fanData(runEngine(doc, 20251130), doc, 0);
    expect(fan.n).toBe(200);
    expect(fan.rows.every((r) => r.values.length === 200)).toBe(true);
    expect(fan.rows.every((r) => r.p10 <= r.median && r.median <= r.p90)).toBe(true);
  });
});

/** A small fan with round numbers for the text and the geometry. */
function smallFan(over: Partial<Fan> = {}): Fan {
  const row = (channel: "app" | "sms" | "email" | "call", label: string, values: number[], pWithin: number) => ({
    channel, label, values, mean: 0, median: quantile(values, 0.5), p10: quantile(values, 0.1), p90: quantile(values, 0.9), pWithin,
  });
  return {
    rows: [
      row("app", "App push", [4, 6, 5], 0.9),
      row("sms", "SMS", [3, 5, 4], 0.4),
      row("email", "Email", [1, 2, 3], 0),
      row("call", "Phone call", [8, 9, 10], 0.85),
    ],
    n: 3,
    leader: 3,
    label: "Robust",
    equivalents: [0],
    max: 11,
    ...over,
  };
}

describe("verdictText", () => {
  test("the leader, its p_within as a count of futures (M6c), the label and the equivalents", () => {
    expect(verdictText(smallFan(), "Careful savers")).toBe(
      "Phone call leads for Careful savers: within 1 point of the best in 3 of 3 futures (Robust), as good: App push",
    );
  });

  test("no equivalents, no tail", () => {
    expect(verdictText(smallFan({ equivalents: [], label: "Leaning", leader: 1 }), "Students")).toBe(
      "SMS leads for Students: within 1 point of the best in 1 of 3 futures (Leaning)",
    );
  });

  test("several equivalents, in display order", () => {
    expect(verdictText(smallFan({ equivalents: [0, 1] }), "X")).toMatch(/, as good: App push, SMS$/);
  });
});

describe("jitter", () => {
  test("the preview's fixed formula, inside -0.5..0.5", () => {
    expect(jitter(0)).toBeCloseTo(49297 / 233280 - 0.5, 15);
    expect(jitter(1)).toBeCloseTo((9301 + 49297) / 233280 - 0.5, 15);
    expect(jitter(30)).toBeCloseTo(((30 * 9301 + 49297) % 233280) / 233280 - 0.5, 15);
    for (let i = 0; i < 200; i++) {
      expect(Math.abs(jitter(i))).toBeLessThanOrEqual(0.5);
    }
  });
});

describe("fanGeometry", () => {
  test("a 600 x 240 canvas: margins, rows, scale", () => {
    const g = fanGeometry(smallFan(), 600, 240);
    expect([g.left, g.right, g.rowH]).toEqual([92, 588, 50]);
    expect(g.rowY).toEqual([39, 89, 139, 189]);
    expect(g.x(0)).toBe(92);
    expect(g.x(11)).toBe(588);
    expect(g.x(5.5)).toBe(340);
  });

  test("a narrow canvas has a narrower label column and wider ticks", () => {
    const g = fanGeometry(smallFan(), 360, 240);
    expect(g.left).toBe(78);
    expect(g.ticks.map((t) => t.v)).toEqual([0, 4, 8]);
  });

  test("ticks every 2 points on a wide canvas, every 5 when the axis passes 24", () => {
    expect(fanGeometry(smallFan(), 600, 240).ticks.map((t) => t.v)).toEqual([0, 2, 4, 6, 8, 10]);
    expect(fanGeometry(smallFan({ max: 30 }), 600, 240).ticks.map((t) => t.v)).toEqual([0, 5, 10, 15, 20, 25, 30]);
    const g = fanGeometry(smallFan(), 600, 240);
    expect(g.ticks.every((t) => t.x === g.x(t.v))).toBe(true);
  });

  test("one dot per future, jittered across 55% of the row", () => {
    const g = fanGeometry(smallFan(), 600, 240);
    expect(g.dots.map((row) => row.length)).toEqual([3, 3, 3, 3]);
    const dot = g.dots[1]?.[2];
    expect(dot?.x).toBe(g.x(4));
    expect(dot?.y).toBeCloseTo(89 + jitter(2) * 50 * 0.55, 12);
  });

  test("median ticks on each row's centre line", () => {
    const g = fanGeometry(smallFan(), 600, 240);
    expect(g.medians).toEqual([
      { x: g.x(5), y: 39 },
      { x: g.x(4), y: 89 },
      { x: g.x(2), y: 139 },
      { x: g.x(9), y: 189 },
    ]);
  });

  test("the ellipse spans the leader's 10th to 90th percentile, 6 px wider each side", () => {
    const g = fanGeometry(smallFan(), 600, 240);
    const lo = g.x(quantile([8, 9, 10], 0.1));
    const hi = g.x(quantile([8, 9, 10], 0.9));
    expect(g.ellipse.cx).toBeCloseTo((lo + hi) / 2, 12);
    expect(g.ellipse.rx).toBeCloseTo((hi - lo) / 2 + 6, 12);
    expect(g.ellipse.cy).toBe(189);
    expect(g.ellipse.ry).toBeCloseTo(21, 12);
  });
});
