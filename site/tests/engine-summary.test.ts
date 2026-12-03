import { describe, expect, test } from "vitest";
import engineJson from "../public/data/v1/engine.json";
import parity from "../fixtures/engine-parity.json";
import { acceptance, decisionValues, type Dims, fanSlice } from "../src/engine/acceptance";
import { noiseTable } from "../src/engine/noise";
import { labelFor, summarize } from "../src/engine/summary";
import type { EngineDoc } from "../src/data/schema-types";

const doc = engineJson as unknown as EngineDoc;
const c = doc.constants;
const n = parity.n;
const d: Dims = { n, T: 10, C: 4, tau: 2, k: 2, l: 2, r: 2 };
const TOL = 1e-9;

function close(a: ArrayLike<number>, b: ArrayLike<number>, tol = TOL): void {
  expect(a.length).toBe(b.length);
  let worst = 0;
  for (let i = 0; i < a.length; i++) worst = Math.max(worst, Math.abs((a[i] ?? 0) - (b[i] ?? 0)));
  expect(worst).toBeLessThanOrEqual(tol);
}

const noised = {
  R: noiseTable(parity.raw.R.p, parity.raw.R.z, doc.cells.R.n_w, c),
  B: noiseTable(parity.raw.B.p, parity.raw.B.z, doc.cells.B.n_w, c),
  S: noiseTable(parity.raw.S.p, parity.raw.S.z, doc.cells.S.n_w, c),
};
const A = acceptance(noised.R, noised.S, noised.B, d);

describe("summaries (parity a)", () => {
  test("labels and thresholds", () => {
    expect(labelFor(0.8, c)).toBe("Robust");
    expect(labelFor(0.79999, c)).toBe("Leaning");
    expect(labelFor(0.5, c)).toBe("Leaning");
    expect(labelFor(0.49, c)).toBe("Depends on assumptions");
  });

  test("every type x offer fan summary equals Python's", () => {
    for (let t = 0; t < 10; t++) {
      for (let o = 0; o < 16; o++) {
        const s = summarize(fanSlice(A, d, t, o), n, 4, c);
        const py = parity.fan[t]?.[o];
        if (!py) throw new Error(`missing fixture ${t} ${o}`);
        expect([s.best, s.label, s.equivalent]).toEqual([py.best, py.label, py.equivalent]);
        close(s.mean, py.mean);
        close(s.p_within_all, py.p_within_all, 0);
        expect(s.p_within).toBe(py.p_within);
      }
    }
  });

  test("near-tie cases just either side of delta exercise all three labels", () => {
    const labels = new Set<string>();
    for (const tie of parity.near_ties) {
      const flat = tie.values.flat();
      const s = summarize(flat, tie.values.length, 3, c);
      expect([s.best, s.label, s.p_within, s.equivalent]).toEqual(
        [tie.summary.best, tie.summary.label, tie.summary.p_within, tie.summary.equivalent]);
      labels.add(s.label);
    }
    expect(labels).toEqual(new Set(["Robust", "Leaning", "Depends on assumptions"]));
  });

  test.each([["channel", 0], ["timing", 1], ["clarity", 2], ["lock_in_months", 3]] as const)(
    "M1's %s decision equals Python's (tested, not shown)", (name, axis) => {
      const { values, options } = decisionValues(A, d, axis);
      const py = parity.m1[name];
      for (let t = 0; t < 10; t++) {
        const v = new Float64Array(n * options);
        for (let s = 0; s < n; s++) for (let o = 0; o < options; o++) v[s * options + o] = values[(s * 10 + t) * options + o] ?? 0;
        const s = summarize(v, n, options, c);
        const p = py[t];
        if (!p) throw new Error(`missing m1 ${name} ${t}`);
        expect([s.best, s.label, s.equivalent, s.p_within]).toEqual([p.best, p.label, p.equivalent, p.p_within]);
        close(s.mean, p.mean);
        expect(Math.abs(s.expected_regret - p.expected_regret)).toBeLessThanOrEqual(TOL);
      }
    });
});
