/** useRun: the engine's futures for a seed, drawn in a Web Worker so the main thread stays free (B-055, from CI's
 * Lighthouse gate: on a slow phone the 200 futures blocked the page for 400 ms). Where workers are missing (tests,
 * old browsers) or fail, it draws on the main thread after the first paint. The last run is kept, so chapters 4 and 5
 * share it. */
import { useEffect, useState } from "react";
import type { EngineDoc } from "../data/schema-types";
import { runEngine, type Run } from "./run";
import type { RunRequest } from "./worker";

let last: Run | null = null;
let worker: Worker | null | undefined;
let nextId = 0;
const waiting = new Map<number, (run: Run | null) => void>();

function engineWorker(): Worker | null {
  if (worker !== undefined) return worker;
  if (typeof Worker === "undefined") {
    worker = null;
    return worker;
  }
  try {
    worker = new Worker(new URL("./worker.ts", import.meta.url), { type: "module" });
    worker.onmessage = (event: MessageEvent<{ id: number; run: Run }>) => {
      waiting.get(event.data.id)?.(event.data.run);
      waiting.delete(event.data.id);
    };
    worker.onerror = () => {
      // A broken worker: every waiting request falls back to the main thread, and so do later ones.
      worker?.terminate();
      worker = null;
      for (const resolve of waiting.values()) resolve(null);
      waiting.clear();
    };
  } catch {
    worker = null;
  }
  return worker;
}

/** Draws the run for seed: in the worker when there is one, else on the main thread in a later task. */
export function drawRun(doc: EngineDoc, seed: number): Promise<Run> {
  if (last?.seed === seed) return Promise.resolve(last);
  const onMain = () =>
    new Promise<Run>((resolve) => {
      setTimeout(() => resolve(runEngine(doc, seed)), 0);
    });
  const target = engineWorker();
  const drawn = target
    ? new Promise<Run | null>((resolve) => {
        const id = nextId++;
        waiting.set(id, resolve);
        const request: RunRequest = { id, doc, seed };
        target.postMessage(request);
      }).then((run) => run ?? onMain())
    : onMain();
  return drawn.then((run) => {
    last = run;
    return run;
  });
}

/** The run for doc and seed, or null while it is drawn (and while doc is null). */
export function useRun(doc: EngineDoc | null, seed: number): Run | null {
  const [run, setRun] = useState<Run | null>(() => (last?.seed === seed ? last : null));
  useEffect(() => {
    if (!doc) return;
    let live = true;
    drawRun(doc, seed).then((drawn) => {
      if (live) setRun(drawn);
    });
    return () => {
      live = false;
    };
  }, [doc, seed]);
  return run?.seed === seed ? run : null;
}

/** For tests: forget the kept run and the worker. */
export function resetRuns(): void {
  last = null;
  worker?.terminate();
  worker = undefined;
  waiting.clear();
}
