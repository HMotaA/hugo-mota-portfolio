/** The engine off the main thread: draws one run of futures for a seed and sends the tables back (transferred, not
 * copied). Chapters 4 and 5 use it through useRun, so the page stays responsive on a slow phone. */
import type { EngineDoc } from "../data/schema-types";
import { runEngine } from "./run";

export interface RunRequest {
  id: number;
  doc: EngineDoc;
  seed: number;
}

self.onmessage = (event: MessageEvent<RunRequest>) => {
  const { id, doc, seed } = event.data;
  const run = runEngine(doc, seed);
  self.postMessage({ id, run }, { transfer: [run.A.buffer, run.R.buffer, run.B.buffer, run.S.buffer] });
};
