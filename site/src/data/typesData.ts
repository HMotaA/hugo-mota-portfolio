/** Loads only types.json (the ten persona types), for chapters that need the types' names and yes-rates but not the
 * galaxy: chapters 4 and 5 no longer download galaxy.json. Once per page visit. */
import { useEffect, useState } from "react";
import { checkContract, defaultFetch, type FetchJson } from "./load";
import type { TypesDoc } from "./schema-types";

let pending: Promise<TypesDoc> | null = null;

/** Fetches types.json from base (default /data/v1) and checks its contract. */
export async function loadTypes(base = "/data/v1", fetchJson: FetchJson = defaultFetch): Promise<TypesDoc> {
  const doc = (await fetchJson(`${base}/types.json`)) as TypesDoc;
  checkContract("types", doc);
  return doc as TypesDoc;
}

/** Shared load (started on first use). resetTypesData() is for tests. */
export function typesData(): Promise<TypesDoc> {
  pending ??= loadTypes();
  return pending;
}

export function resetTypesData(): void {
  pending = null;
}

export interface TypesDataState {
  data: TypesDoc | null;
  error: string | null;
}

/** { data, error }: both null while loading. */
export function useTypesData(): TypesDataState {
  const [state, setState] = useState<TypesDataState>({ data: null, error: null });
  useEffect(() => {
    let live = true;
    typesData().then(
      (data) => live && setState({ data, error: null }),
      (error: unknown) => live && setState({ data: null, error: error instanceof Error ? error.message : String(error) }),
    );
    return () => {
      live = false;
    };
  }, []);
  return state;
}
