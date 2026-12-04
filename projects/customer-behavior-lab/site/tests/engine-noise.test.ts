import { describe, expect, test } from "vitest";
import engineJson from "../public/data/v1/engine.json";
import parity from "../fixtures/engine-parity.json";
import { cellSd, noiseCell, noiseTable } from "../src/engine/noise";
import type { EngineDoc } from "../src/data/schema-types";

const doc = engineJson as unknown as EngineDoc;
const c = doc.constants;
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

describe("noise (parity a)", () => {
  test("thin cells get at least the floor sd", () => {
    expect(cellSd(99, c)).toBe(Math.max(c.sigma_model, c.thin_floor_sd));
    expect(cellSd(100, c)).toBe(c.sigma_model);
  });
  test("clips before the logit, so 0 and 1 stay finite", () => {
    expect(Number.isFinite(noiseCell(0, 0, 500, c))).toBe(true);
    expect(noiseCell(1, 0, 500, c)).toBeCloseTo(1 - c.clip, 12);
  });
  test("the fixture has thin and thick cells", () => {
    const all = [...doc.cells.R.n_w, ...doc.cells.B.n_w, ...doc.cells.S.n_w];
    expect(all.some((w) => w < c.thin_n)).toBe(true);
    expect(all.some((w) => w >= c.thin_n)).toBe(true);
  });
  test.each(["R", "B", "S"] as const)("noised %s equals Python to 1e-9", (name) => {
    close(noised[name], parity.cells[name]);
  });
});
