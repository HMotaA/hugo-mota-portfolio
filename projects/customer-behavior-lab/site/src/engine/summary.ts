/** Engine step 3: how sure is a choice? (engine.regret_summary in Python.) For a futures x options matrix: each
 * option's mean, the best option (highest mean, first on ties), each option's p_within (share of futures within
 * delta of that future's best), the label and the equivalent options. */

import type { Constants } from "./noise";

export type Label = "Robust" | "Leaning" | "Depends on assumptions";

export interface Summary {
  mean: number[];            // per option: average over the n futures
  best: number;              // index of the highest mean; on a tie, the lowest index
  p_within: number;          // p_within_all[best]
  label: Label;              // labelFor(p_within)
  equivalent: number[];      // every other option o (o !== best) with p_within_all[o] >= robust, in index order
  p_within_all: number[];    // per option: (number of futures where top - v <= delta + tie_eps) / n
  expected_regret: number;   // average over futures of (top - v[best])
}

/** Robust if p >= robust, Leaning if p >= leaning, Depends on assumptions otherwise. */
export function labelFor(p: number, c: Constants): Label {
  if (p >= c.robust) return "Robust";
  if (p >= c.leaning) return "Leaning";
  return "Depends on assumptions";
}

/** Summarise v, n futures x m options, row-major (future s, option o at s * m + o). */
export function summarize(v: ArrayLike<number>, n: number, m: number, c: Constants): Summary {
  const tol = c.delta + c.tie_eps;

  // Use typed arrays throughout — they never return undefined on index access
  const meanSum = new Float64Array(m);
  const withinCount = new Uint32Array(m);

  for (let s = 0; s < n; s++) {
    // Find top of this future (row)
    let top = -Infinity;
    for (let o = 0; o < m; o++) {
      const val = v[s * m + o] ?? 0;
      if (val > top) top = val;
    }

    for (let o = 0; o < m; o++) {
      const val = v[s * m + o] ?? 0;
      meanSum[o] = (meanSum[o] ?? 0) + val;
      if (top - val <= tol) withinCount[o] = (withinCount[o] ?? 0) + 1;
    }
  }

  // Convert to number[] for output — build via Array.from so the result is never undefined
  const mean = Array.from(meanSum, (x) => x / n);
  const p_within_all = Array.from(withinCount, (x) => x / n);

  // Best: highest mean, first index on ties (strict >) — use local vars to avoid indexed access
  let best = 0;
  let bestMean: number = mean[0] ?? 0;
  for (let o = 1; o < m; o++) {
    const curMean: number = mean[o] ?? 0;
    if (curMean > bestMean) { best = o; bestMean = curMean; }
  }

  // expected_regret: average over futures of (top - v[s * m + best])
  let expectedRegret = 0;
  for (let s = 0; s < n; s++) {
    let top = -Infinity;
    for (let o = 0; o < m; o++) {
      const val = v[s * m + o] ?? 0;
      if (val > top) top = val;
    }
    expectedRegret += top - (v[s * m + best] ?? 0);
  }
  expectedRegret /= n;

  const p_within: number = p_within_all[best] ?? 0;
  const label = labelFor(p_within, c);

  // Equivalent: options other than best with p_within_all[o] >= robust
  const equivalent: number[] = [];
  for (let o = 0; o < m; o++) {
    if (o !== best && (p_within_all[o] ?? 0) >= c.robust) equivalent.push(o);
  }

  return { mean, best, p_within, label, equivalent, p_within_all, expected_regret: expectedRegret };
}
