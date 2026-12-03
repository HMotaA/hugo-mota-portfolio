import { expect, test } from "vitest";
import engineJson from "../public/data/v1/engine.json";
import { runEngine } from "../src/engine/run";
import type { EngineDoc } from "../src/data/schema-types";

/** M4 done-when 5 (CI part): a reseed of 200 futures for every cell, median of 5 runs after 2 warm-ups, <= 150 ms. */
test("a reseed of 200 futures takes at most 150 ms (median of 5 after 2 warm-ups)", () => {
  const doc = engineJson as unknown as EngineDoc;
  runEngine(doc, 1);
  runEngine(doc, 2);
  const times: number[] = [];
  for (let k = 0; k < 5; k++) {
    const t0 = performance.now();
    runEngine(doc, 100 + k);
    times.push(performance.now() - t0);
  }
  const median = [...times].sort((a, b) => a - b)[2] ?? Infinity;
  console.info(`engine reseed median ${median.toFixed(1)} ms`);
  expect(median).toBeLessThanOrEqual(150);
});
