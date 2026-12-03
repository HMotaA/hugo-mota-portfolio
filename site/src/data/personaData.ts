/** Loads persona.json (chapter 3's customers, cards and recorded answers) for chapter 3 only, once per page visit. */
import { useEffect, useState } from "react";
import { checkContract, defaultFetch, type FetchJson } from "./load";
import type { PersonaDoc } from "./schema-types";

let pending: Promise<PersonaDoc> | null = null;

/** Fetches persona.json from base (default /data/v1), checks its contract and that every type has four customers with
 * three answers each. */
export async function loadPersona(base = "/data/v1", fetchJson: FetchJson = defaultFetch): Promise<PersonaDoc> {
  const doc = (await fetchJson(`${base}/persona.json`)) as PersonaDoc;
  checkContract("persona", doc);
  for (const type of doc.types) {
    if (type.customers.length !== 4) {
      throw new Error(`persona.json: type ${type.type_id} has ${type.customers.length} customers, expected 4`);
    }
    for (const customer of type.customers) {
      if (customer.answers.length !== 3) {
        throw new Error(`persona.json: customer ${customer.customer_id} has ${customer.answers.length} answers, expected 3`);
      }
    }
  }
  return doc;
}

/** Shared load (started on first use). resetPersonaData() is for tests. */
export function personaData(): Promise<PersonaDoc> {
  pending ??= loadPersona();
  return pending;
}

export function resetPersonaData(): void {
  pending = null;
}

export interface PersonaDataState {
  data: PersonaDoc | null;
  error: string | null;
}

/** { data, error }: both null while loading. */
export function usePersonaData(): PersonaDataState {
  const [state, setState] = useState<PersonaDataState>({ data: null, error: null });
  useEffect(() => {
    let live = true;
    personaData().then(
      (data) => live && setState({ data, error: null }),
      (error: unknown) => live && setState({ data: null, error: error instanceof Error ? error.message : String(error) }),
    );
    return () => {
      live = false;
    };
  }, []);
  return state;
}
