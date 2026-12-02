/** Engine step 1 after the draws: model and thin-cell noise on the logit scale (engine.draw_cells in Python).
 * A cell's Beta draw p is clipped, moved by sd * z on the logit scale, and mapped back to a probability. */

import type { EngineDoc } from "../data/schema-types";

export type Constants = EngineDoc["constants"];

/** The noise sd for a cell with n_w weighted messages: sigma_model, at least thin_floor_sd when the cell is thin. */
export function cellSd(nW: number, c: Constants): number {
  return nW < c.thin_n ? Math.max(c.sigma_model, c.thin_floor_sd) : c.sigma_model;
}

/** One noised cell: clip p to [clip, 1 - clip], add sd * z on the logit scale, back to a probability. */
export function noiseCell(p: number, z: number, nW: number, c: Constants): number {
  const q = Math.min(Math.max(p, c.clip), 1 - c.clip);
  return 1 / (1 + Math.exp(-(Math.log(q / (1 - q)) + cellSd(nW, c) * z)));
}

/** A whole table for n futures: p and z hold n x cells values (future-major: future s, cell i at s * cells + i). */
export function noiseTable(
  p: ArrayLike<number>,
  z: ArrayLike<number>,
  nW: readonly number[],
  c: Constants,
): Float64Array {
  const cells = nW.length;
  const out = new Float64Array(p.length);
  for (let j = 0; j < p.length; j++) {
    out[j] = noiseCell(p[j] ?? 0, z[j] ?? 0, nW[j % cells] ?? 0, c);
  }
  return out;
}
