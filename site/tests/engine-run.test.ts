import { describe, expect, test } from "vitest";
import engineJson from "../public/data/v1/engine.json";
import reference from "../fixtures/engine-reference.json";
import { fanSlice, offerCount } from "../src/engine/acceptance";
import { runCached, runEngine } from "../src/engine/run";
import { summarize } from "../src/engine/summary";
import type { EngineDoc } from "../src/data/schema-types";

const doc = engineJson as unknown as EngineDoc;
const c = doc.constants;
const K = reference.k;
const N = reference.n;
const [T, O, C] = reference.shape as [number, number, number];

/** numpy's default percentile: linear interpolation between the order statistics. */
function percentile(values: number[], q: number): number {
  const s = [...values].sort((a, b) => a - b);
  const pos = (s.length - 1) * q;
  const lo = Math.floor(pos);
  const hi = Math.ceil(pos);
  return (s[lo] ?? 0) + ((s[hi] ?? 0) - (s[lo] ?? 0)) * (pos - lo);
}

describe("runEngine", () => {
  test("shape, determinism by seed, and probabilities in [0, 1]", () => {
    const a = runEngine(doc, 42, 20);
    const b = runEngine(doc, 42, 20);
    expect(a.dims).toEqual({ n: 20, T: 10, C: 4, tau: 2, k: 2, l: 2, r: 2 });
    expect(a.A).toHaveLength(20 * 10 * 4 * 16);
    expect(Array.from(a.A)).toEqual(Array.from(b.A));
    expect(runEngine(doc, 43, 20).A[0]).not.toBe(a.A[0]);
    expect(a.A.every((x) => x >= 0 && x <= 1)).toBe(true);
    expect(runEngine(doc, 1).dims.n).toBe(200);
  });
  test("runCached reuses the run for the same seed", () => {
    expect(runCached(doc, 7)).toBe(runCached(doc, 7));
    expect(runCached(doc, 8)).not.toBe(runCached(doc, 7));
  });
});

/** A wrong sampler shows as a systematic shift across many cells, not one outlier: 640 correlated cells per statistic,
 * and Python against itself (other seeds) already reaches z = 4.4. So each statistic passes when the average z over
 * all cells is near 0 (|mean z| <= 0.25: the bias check), no cell is beyond 6 standard errors, and at most 0.5% of
 * cells (3) are beyond 5. */
const BIAS = 0.25;
const HARD = 6;
const SOFT = 5;
const SOFT_SHARE = 0.005;

describe("parity (b): 50 browser runs against Python's 50-seed reference", () => {
  const mean = new Float64Array(K * T * O * C);
  const q10 = new Float64Array(K * T * O * C);
  const q90 = new Float64Array(K * T * O * C);
  const pw = new Float64Array(K * T * O * C);
  const leaders: number[][][] = Array.from({ length: T }, () => Array.from({ length: O }, () => []));
  const labels: string[][][] = Array.from({ length: T }, () => Array.from({ length: O }, () => []));
  for (let k = 0; k < K; k++) {
    const run = runEngine(doc, 5000 + k);
    expect(offerCount(run.dims)).toBe(O);
    for (let t = 0; t < T; t++) {
      for (let o = 0; o < O; o++) {
        const v = fanSlice(run.A, run.dims, t, o);
        const s = summarize(v, N, C, c);
        leaders[t]?.[o]?.push(s.best);
        labels[t]?.[o]?.push(s.label);
        for (let ch = 0; ch < C; ch++) {
          const col = Array.from({ length: N }, (_, f) => v[f * C + ch] ?? 0);
          const i = ((k * T + t) * O + o) * C + ch;
          mean[i] = s.mean[ch] ?? 0;
          q10[i] = percentile(col, 0.1);
          q90[i] = percentile(col, 0.9);
          pw[i] = s.p_within_all[ch] ?? 0;
        }
      }
    }
  }
  const avg = (x: Float64Array, cell: number) => {
    let sum = 0;
    for (let k = 0; k < K; k++) sum += x[k * T * O * C + cell] ?? 0;
    return sum / K;
  };
  /** z-scores of the browser's seed-average against Python's, per cell (floor guards a zero spread). */
  const zScores = (x: Float64Array, ref: { mean: number[]; sd: number[] }, floor: number) =>
    Array.from({ length: T * O * C }, (_, cell) => (avg(x, cell) - (ref.mean[cell] ?? 0)) / Math.max(floor, (ref.sd[cell] ?? 0) * Math.sqrt(2 / K)));
  const verdict = (z: number[]) => ({
    bias: Math.abs(z.reduce((sum, v) => sum + v, 0) / z.length) <= BIAS,
    hard: z.every((v) => Math.abs(v) <= HARD),
    soft: z.filter((v) => Math.abs(v) > SOFT).length <= Math.floor(SOFT_SHARE * z.length),
  });
  const pass = { bias: true, hard: true, soft: true };

  test("mean acceptance per type x offer x channel: no bias, no outlier beyond 6 SE", () => {
    expect(verdict(zScores(mean, reference.mean, 1e-9))).toEqual(pass);
  });
  test("10th and 90th percentiles: no bias, no outlier beyond 6 SE", () => {
    expect(verdict(zScores(q10, reference.q10, 1e-9))).toEqual(pass);
    expect(verdict(zScores(q90, reference.q90, 1e-9))).toEqual(pass);
  });
  test("p_within: no bias, no outlier beyond 6 SE (spread floored at 1/200 for always-0-or-1 cells)", () => {
    expect(verdict(zScores(pw, reference.p_within, 1 / 200))).toEqual(pass);
  });
  test("the checks would catch a 1% shift in the sampler (sensitivity)", () => {
    const shifted = mean.map((x) => x * 1.01);
    expect(verdict(zScores(shifted, reference.mean, 1e-9)).bias).toBe(false);
  });
  test("the leading channel is one Python led with, or practically tied with Python's best (within delta)", () => {
    for (let t = 0; t < T; t++) {
      for (let o = 0; o < O; o++) {
        const allowed = new Set(reference.leaders[t]?.[o] ?? []);
        const means = [0, 1, 2, 3].map((ch) => reference.mean.mean[(t * O + o) * C + ch] ?? 0);
        const top = Math.max(...means);
        means.forEach((m, ch) => { if (top - m <= c.delta) allowed.add(ch); });
        for (const b of leaders[t]?.[o] ?? []) expect(allowed.has(b)).toBe(true);
      }
    }
  });
  test("stable labels match; borderline ones (under 95% agreement in Python) are listed, not compared", () => {
    let compared = 0;
    for (let t = 0; t < T; t++) {
      for (let o = 0; o < O; o++) {
        const ref = reference.labels[t]?.[o];
        if (!ref || ref.share < 0.95) continue;
        const got = labels[t]?.[o] ?? [];
        const same = got.filter((l) => l === ref.label).length / got.length;
        expect(same).toBeGreaterThanOrEqual(0.8);
        compared++;
      }
    }
    expect(compared).toBeGreaterThanOrEqual(140);
  });
});
