/** With ?bench in the URL, chapter 5 times 10 reseeds on this device and shows the median, for phones, which have no
 * console. It starts half a second after the engine loads, so the page draws first. Nothing shows without ?bench. */

import { useEffect, useState } from "react";
import { useSearchParams } from "react-router";
import type { EngineDoc } from "../data/schema-types";
import { benchReseed, type BenchResult } from "../engine/bench";

export const BENCH_DELAY_MS = 500;

export function BenchNote({ doc }: { doc: EngineDoc | null }) {
  const [params] = useSearchParams();
  const on = params.has("bench");
  const [result, setResult] = useState<BenchResult | null>(null);

  useEffect(() => {
    if (!on || !doc) return;
    const timer = setTimeout(() => setResult(benchReseed(doc)), BENCH_DELAY_MS);
    return () => clearTimeout(timer);
  }, [on, doc]);

  if (!on) return null;

  return (
    <p className="note bench" role="status">
      {result === null
        ? "Timing 10 reseeds…"
        : `Reseed of 200 futures: median ${result.median.toFixed(0)} ms over ${result.times.length} runs, after 2 warm-ups.`}
    </p>
  );
}
