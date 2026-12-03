/** The ?bench measurement (M4 done-when 5): how long a reseed of every future takes on this device, as the median of
 * warm runs. Each run uses a new seed, so every run draws anew. */

import type { EngineDoc } from "../data/schema-types";
import { runEngine } from "./run";

export interface BenchResult {
  median: number;   // milliseconds, the median of times
  times: number[];  // milliseconds per timed run, in order
}

/** The median of values (the mean of the middle two for an even count); 0 for none. */
export function median(values: readonly number[]): number {
  if (values.length === 0) return 0;
  const sorted = [...values].sort((a, b) => a - b);
  const mid = Math.floor(sorted.length / 2);
  const lo = sorted[mid - 1] as number;
  const hi = sorted[mid] as number;
  return sorted.length % 2 === 1 ? hi : (lo + hi) / 2;
}

/** Times `runs` reseeds after `warm` untimed ones (seeds 1, 2, 3, … in order). */
export function benchReseed(
  doc: EngineDoc,
  runs = 10,
  warm = 2,
  now: () => number = () => performance.now(),
): BenchResult {
  const times: number[] = [];
  for (let k = 0; k < warm; k++) {
    runEngine(doc, 1 + k);
  }
  for (let k = 0; k < runs; k++) {
    const t0 = now();
    runEngine(doc, 1 + warm + k);
    times.push(now() - t0);
  }
  return { median: median(times), times };
}
