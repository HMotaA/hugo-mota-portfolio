/** Engine run: draw n futures of every cell from its Beta posterior with a seeded generator, add the noise and compute
 * acceptance for every offer. The order of draws is fixed: all Beta draws of R, then of B, then of S (future by
 * future, cell by cell), then all normals in the same order. A run is kept per seed, so picking another type or
 * offer re-slices the same futures. */

import { acceptance, type Dims } from "./acceptance";
import { noiseTable } from "./noise";
import { betaDraw, mulberry32, normal } from "./random";
import type { EngineDoc } from "../data/schema-types";

/** A: acceptance for every future, type, channel and offer. R, B, S: the noised cell tables the run drew (for the
 * rivers in chapter 4), future-major as in engine.json. */
export interface Run { seed: number; dims: Dims; A: Float64Array; R: Float64Array; B: Float64Array; S: Float64Array }

/** The axis sizes of a run from the document's levels. */
export function dimsOf(doc: EngineDoc, n: number): Dims {
  return {
    n,
    T: doc.n_types,
    C: doc.levels.channel.length,
    tau: doc.levels.timing.length,
    k: doc.levels.clarity.length,
    l: doc.levels.lock_in_months.length,
    r: doc.levels.rate_pct.length,
  };
}

function drawBetaTable(alpha: readonly number[], betaP: readonly number[], n: number, random: () => number): Float64Array {
  const cells = alpha.length;
  const out = new Float64Array(n * cells);
  for (let s = 0; s < n; s++) {
    for (let i = 0; i < cells; i++) {
      out[s * cells + i] = betaDraw(alpha[i] ?? 1, betaP[i] ?? 1, random);
    }
  }
  return out;
}

function drawNormalTable(n: number, cells: number, random: () => number): Float64Array {
  const out = new Float64Array(n * cells);
  for (let j = 0; j < out.length; j++) {
    out[j] = normal(random);
  }
  return out;
}

let last: Run | null = null;

/** n futures for every type, channel and offer, from one seed. */
export function runEngine(doc: EngineDoc, seed: number, n: number = doc.constants.n_scenarios): Run {
  const random = mulberry32(seed);

  // Step 1: Beta draws — all R, then B, then S (future by future, cell by cell)
  const pR = drawBetaTable(doc.cells.R.alpha, doc.cells.R.beta, n, random);
  const pB = drawBetaTable(doc.cells.B.alpha, doc.cells.B.beta, n, random);
  const pS = drawBetaTable(doc.cells.S.alpha, doc.cells.S.beta, n, random);

  // Step 2: Normal draws — all R, then B, then S (in index order)
  const cellsR = doc.cells.R.n_w.length;
  const cellsB = doc.cells.B.n_w.length;
  const cellsS = doc.cells.S.n_w.length;

  const zR = drawNormalTable(n, cellsR, random);
  const zB = drawNormalTable(n, cellsB, random);
  const zS = drawNormalTable(n, cellsS, random);

  // Apply noise table for each
  const noisedR = noiseTable(pR, zR, doc.cells.R.n_w, doc.constants);
  const noisedB = noiseTable(pB, zB, doc.cells.B.n_w, doc.constants);
  const noisedS = noiseTable(pS, zS, doc.cells.S.n_w, doc.constants);

  // Step 3: acceptance(R, S, B, dims)
  const dims = dimsOf(doc, n);
  return { seed, dims, A: acceptance(noisedR, noisedS, noisedB, dims), R: noisedR, B: noisedB, S: noisedS };
}

/** runEngine, kept for the last seed: the same seed returns the same run without drawing again. */
export function runCached(doc: EngineDoc, seed: number): Run {
  if (last?.seed !== seed) {
    last = runEngine(doc, seed);
  }
  return last;
}
