import { describe, expect, test } from "vitest";
import engineJson from "../public/data/v1/engine.json";
import parity from "../fixtures/engine-parity.json";
import { acceptance, decisionValues, type Dims, fanSlice, offerCount } from "../src/engine/acceptance";
import { noiseTable } from "../src/engine/noise";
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

describe("acceptance and slices (parity a)", () => {
  test("A for every offer equals Python to 1e-9", () => {
    expect(parity.A_shape).toEqual([n, 10, 4, 2, 2, 2, 2]);
    expect(offerCount(d)).toBe(16);
    close(A, parity.A);
  });
  test("a fan slice is futures x channels for one type and offer", () => {
    const v = fanSlice(A, d, 3, 5);
    expect(v).toHaveLength(n * 4);
    expect(v[2 * 4 + 1]).toBe(A[((2 * 10 + 3) * 4 + 1) * 16 + 5]);
  });
});

describe("decision values (M1's decisions; checked by brute force)", () => {
  test.each([0, 1, 2, 3] as const)("axis %i: per future, type and option, the best A over every other lever", (axis) => {
    const { values, options } = decisionValues(A, d, axis);
    const sizes = [d.C, d.tau, d.k, d.l, d.r];
    expect(options).toBe(sizes[axis]);
    expect(values).toHaveLength(n * 10 * options);
    for (let s = 0; s < n; s += 7) {
      for (let t = 0; t < 10; t += 3) {
        const best = new Array<number>(options).fill(-Infinity);
        for (let c = 0; c < d.C; c++) for (let ta = 0; ta < d.tau; ta++) for (let k = 0; k < d.k; k++)
          for (let l = 0; l < d.l; l++) for (let r = 0; r < d.r; r++) {
            const idx = [c, ta, k, l, r];
            const v = A[((((((s * 10 + t) * d.C + c) * d.tau + ta) * d.k + k) * d.l + l) * d.r) + r] ?? -Infinity;
            const o = idx[axis] ?? 0;
            best[o] = Math.max(best[o] ?? -Infinity, v);
          }
        expect(Array.from(values.slice((s * 10 + t) * options, (s * 10 + t + 1) * options))).toEqual(best);
      }
    }
  });
});

