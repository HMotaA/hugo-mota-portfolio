/** Loads evidence.json (chapter 6: the 2010 test, the AI layer, the 2008-09 checks; chapter 7: E6) once per visit. */
import { useEffect, useState } from "react";
import { checkContract, defaultFetch, type FetchJson } from "./load";
import type { EvidenceDoc } from "./schema-types";

let pending: Promise<EvidenceDoc> | null = null;

/** Fetches evidence.json from base (default /data/v1), checks its contract and that the 2010 result has its three
 * real-data systems, the AI layer its four cells and E6 its eight comparisons. */
export async function loadEvidence(base = "/data/v1", fetchJson: FetchJson = defaultFetch): Promise<EvidenceDoc> {
  const doc = (await fetchJson(`${base}/evidence.json`)) as EvidenceDoc;
  checkContract("evidence", doc);
  if (doc.e8.systems.length !== 3) throw new Error(`evidence.json: ${doc.e8.systems.length} systems, expected 3`);
  if (doc.ai_layer.cells.length !== 4) throw new Error(`evidence.json: ${doc.ai_layer.cells.length} cells, expected 4`);
  if (doc.e6.comparisons.length !== 8) throw new Error(`evidence.json: ${doc.e6.comparisons.length} E6 comparisons, expected 8`);
  return doc;
}

/** Shared load (started on first use). resetEvidenceData() is for tests. */
export function evidenceData(): Promise<EvidenceDoc> {
  pending ??= loadEvidence();
  return pending;
}

export function resetEvidenceData(): void {
  pending = null;
}

export interface EvidenceDataState {
  data: EvidenceDoc | null;
  error: string | null;
}

/** { data, error }: both null while loading. */
export function useEvidenceData(): EvidenceDataState {
  const [state, setState] = useState<EvidenceDataState>({ data: null, error: null });
  useEffect(() => {
    let live = true;
    evidenceData().then(
      (data) => live && setState({ data, error: null }),
      (error: unknown) => live && setState({ data: null, error: error instanceof Error ? error.message : String(error) }),
    );
    return () => {
      live = false;
    };
  }, []);
  return state;
}
