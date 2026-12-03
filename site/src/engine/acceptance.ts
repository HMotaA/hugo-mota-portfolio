/** Engine step 2: acceptance A = R * S + (1 - R) * B for every offer (engine.acceptance in Python), its slices, and
 * M1's decision values. All arrays are flat and row-major: future first, then type, channel, timing, clarity,
 * lock-in, rate, as in engine.json. */

import type { EngineDoc } from "../data/schema-types";
import type { Offer } from "./offer";

/** The sizes of the axes: n futures, T types, C channels, then timing, clarity, lock-in, rate. */
export interface Dims { n: number; T: number; C: number; tau: number; k: number; l: number; r: number }

/** Offers per channel: timing x clarity x lock-in x rate (16). */
export const offerCount = (d: Dims): number => d.tau * d.k * d.l * d.r;

/** A for every future, type, channel and offer: n x T x C x tau x k x l x r. */
export function acceptance(R: ArrayLike<number>, S: ArrayLike<number>, B: ArrayLike<number>, d: Dims): Float64Array {
  const O = offerCount(d);
  const A = new Float64Array(d.n * d.T * d.C * O);
  for (let sc = 0; sc < d.n * d.T * d.C; sc++) {
    const b = B[sc] ?? 0;
    for (let o = 0; o < O; o++) {
      const tau = Math.floor(o / (d.k * d.l * d.r));
      const r = R[sc * d.tau + tau] ?? 0;
      const i = sc * O + o;
      A[i] = r * (S[i] ?? 0) + (1 - r) * b;
    }
  }
  return A;
}

/** Futures x channels for type t and offer o (o in engine order: timing, clarity, lock-in, rate). */
export function fanSlice(A: ArrayLike<number>, d: Dims, t: number, o: number): Float64Array {
  const O = offerCount(d);
  const out = new Float64Array(d.n * d.C);
  for (let s = 0; s < d.n; s++) {
    for (let c = 0; c < d.C; c++) {
      out[s * d.C + c] = A[((s * d.T + t) * d.C + c) * O + o] ?? 0;
    }
  }
  return out;
}

/** M1's decision values: for each future and type, the best A over every other lever, per option of one lever.
 * axis: 0 channel, 1 timing, 2 clarity, 3 lock-in. Returns n x T x options. */
export function decisionValues(A: ArrayLike<number>, d: Dims, axis: 0 | 1 | 2 | 3): { values: Float64Array; options: number } {
  const sizes = [d.C, d.tau, d.k, d.l, d.r];
  const options = sizes[axis] ?? 1;
  const per = d.C * offerCount(d);
  const values = new Float64Array(d.n * d.T * options).fill(-Infinity);
  for (let st = 0; st < d.n * d.T; st++) {
    for (let j = 0; j < per; j++) {
      let rest = j;
      const idx = [0, 0, 0, 0, 0];
      for (let a = 4; a >= 0; a--) {
        const size = sizes[a] ?? 1;
        idx[a] = rest % size;
        rest = Math.floor(rest / size);
      }
      const v = A[st * per + j] ?? -Infinity;
      const at = st * options + (idx[axis] ?? 0);
      if (v > (values[at] ?? -Infinity)) values[at] = v;
    }
  }
  return { values, options };
}

/** An offer's index in engine order (timing, clarity, lock-in, rate) and its timing index; throws for an unknown level. */
export function offerIndex(levels: EngineDoc["levels"], offer: Offer): { o: number; tau: number } {
  const tau = levels.timing.indexOf(offer.timing);
  const k = levels.clarity.indexOf(offer.clarity);
  const l = levels.lock_in_months.indexOf(offer.lock_in_months);
  const r = levels.rate_pct.indexOf(offer.rate_pct);
  if ([tau, k, l, r].some((x) => x === -1)) throw new Error(`Unknown offer level: ${JSON.stringify(offer)}`);
  const o = ((tau * levels.clarity.length + k) * levels.lock_in_months.length + l) * levels.rate_pct.length + r;
  return { o, tau };
}
