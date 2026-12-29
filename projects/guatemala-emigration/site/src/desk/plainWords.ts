// Plain words for the desk (M10, proposal D). The recorded answers quote database queries and Spanish field names;
// the page shows what they mean instead. Only the wording on the page changes: data/mesa.json keeps the recorded text,
// and the desk's lead line says so and links to it.

// What each recorded phrase becomes, in this order. Every entry is a phrase of data/mesa.json
// (tests/plain-words.test.ts), so a new recording that needs another entry fails there, not on the page.
export const PLAIN_PHRASES: readonly (readonly [recorded: string, plain: string])[] = [
  [" (en_propiedad)", ""],
  ["households in the en_propiedad condition", "households that own their dwelling"],
  ["the accepted cell for en_propiedad", "the accepted cell for owned dwellings"],
  ["gives total_hogares of", "gives a household total of"],
  ["the en_propiedad cell", "the owned cell"],
  ["cedido_prestado", "given or lent"],
  ["en_alquiler", "rented"],
  ["otra_condicion", "other"],
  [" (o09_no_calificados)", ""],
  ["the variable o09_no_calificados", "unskilled occupations"],
  ["verificado: suma de municipios = departamento", "verified: the municipalities add up to the department"],
];

// What each published table a recorded query reads holds.
export const TABLE_WORDS: Record<string, string> = {
  gap_map: "shares and predictions by municipality",
  municipios: "list of municipalities",
  remesas_municipio: "remittances by municipality",
  emigrantes_sexo_edad: "listed emigrants by sex and age",
};

// What each document section a recorded answer cites is called there, by its recorded id (its heading as a slug).
export const SECTION_WORDS: Record<string, string> = {
  "1-which-model-the-bake-off-prereg-3-4": "section 1, \u201cWhich model\u201d",
};

/** A cited section by its name in the document; an id without a name is never printed. */
export function plainSection(id: string): string {
  return SECTION_WORDS[id] ?? "a section of this document";
}

/** A recorded text with its field names in plain words; a text without any comes back unchanged. */
export function plainText(recorded: string): string {
  return PLAIN_PHRASES.reduce((text, [from, to]) => text.replaceAll(from, to), recorded);
}

/** Which tables a recorded query read, in plain words, and whether it calculated from them or only looked them up. */
export function plainQuery(sql: string): string {
  const names = [...sql.matchAll(/\b(?:FROM|JOIN)\s+(\w+)/gi)].map((m) => m[1] ?? "");
  const tables = [...new Set(names)].map((n) => TABLE_WORDS[n] ?? "another published table");
  const verb = /\b(?:SUM|ROUND)\s*\(/i.test(sql) ? "calculated from" : "read from";
  const women = /\bsexo\s*=\s*'mujer'/i.test(sql) ? ", women only" : "";
  return tables.length === 0 ? "a query on the published tables" : `${verb}: ${tables.join("; ")}${women}`;
}
