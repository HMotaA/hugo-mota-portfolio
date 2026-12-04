/** The run's seed lives in the URL (?seed=), so a shared link or a reload shows the same 200 futures. "Run again"
 * moves to the next seed of a fixed sequence, so the page never needs Math.random. */
import { useCallback } from "react";
import { useSearchParams } from "react-router";

export const MAX_SEED = 4294967295;

/** 0..MAX_SEED for a plain decimal (no signs, spaces, decimals or leading zeros); null for anything else. */
export function parseSeedParam(value: string | null): number | null {
  if (value === null || !/^(?:0|[1-9]\d{0,9})$/.test(value)) {
    return null;
  }
  const num = Number(value);
  return num <= MAX_SEED ? num : null;
}

/** The next seed: one step of a 32-bit linear congruential generator (Numerical Recipes constants). */
export function nextSeed(seed: number): number {
  return (Math.imul(seed, 1664525) + 1013904223) >>> 0;
}

/** [the seed in the URL, or fallback; a function that writes the next seed to the URL as a new history entry]. */
export function useSeed(fallback: number): [number, () => void] {
  const [params, setParams] = useSearchParams();
  const seed = parseSeedParam(params.get("seed")) ?? fallback;
  const runAgain = useCallback(
    () => setParams((current) => {
      const copy = new URLSearchParams(current);
      copy.set("seed", String(nextSeed(seed)));
      return copy;
    }),
    [seed, setParams],
  );
  return [seed, runAgain];
}
