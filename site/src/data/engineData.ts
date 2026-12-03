/** Loads the engine data (engine.json) for chapters 4 and 5 only, once per page visit. Kept apart from loadSiteData so
 * the home page never fetches it. */
import { useEffect, useState } from "react";
import { checkContract, defaultFetch, type FetchJson } from "./load";
import type { EngineDoc } from "./schema-types";

let pending: Promise<EngineDoc> | null = null;

/** Fetches engine.json from base (default /data/v1), checks its contract and that every table array fills its shape. */
export async function loadEngineData(base = "/data/v1", fetchJson: FetchJson = defaultFetch): Promise<EngineDoc> {
  const doc = (await fetchJson(`${base}/engine.json`)) as EngineDoc;
  checkContract("engine", doc);
  for (const name of ["R" as const, "B" as const, "S" as const]) {
    const expected = doc.cells[name].shape.reduce((a, b) => a * b, 1);
    for (const field of ["alpha" as const, "beta" as const, "n_w" as const]) {
      const length = doc.cells[name][field].length;
      if (length !== expected) {
        throw new Error(`engine.json: cells.${name}.${field} holds ${length} values, expected ${expected}`);
      }
    }
  }
  return doc;
}

/** Shared load (started on first use). resetEngineData() is for tests. */
export function engineData(): Promise<EngineDoc> {
  pending ??= loadEngineData();
  return pending;
}

export function resetEngineData(): void {
  pending = null;
}

export interface EngineDataState {
  data: EngineDoc | null;
  error: string | null;
}

/** { data, error }: both null while loading. */
export function useEngineData(): EngineDataState {
  const [state, setState] = useState<EngineDataState>({ data: null, error: null });
  useEffect(() => {
    let live = true;
    engineData().then(
      (data) => live && setState({ data, error: null }),
      (error: unknown) => live && setState({ data: null, error: error instanceof Error ? error.message : String(error) }),
    );
    return () => {
      live = false;
    };
  }, []);
  return state;
}
