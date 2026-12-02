import { describe, expect, test } from "vitest";
import engineJson from "../public/data/v1/engine.json";
import parity from "../fixtures/engine-parity.json";
import { acceptance, type Dims, fanSlice, offerCount } from "../src/engine/acceptance";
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
