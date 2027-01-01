// What each data file must hold before its section is drawn (2027-01-01). A page left open can load a newer version's
// file; one that lacked a field was drawn with "undefined", "NaN" or a count called hidden that was not. Now the section
// says that it could not be shown (SectionGuard.tsx).

/** A kind of value, "?" when null is allowed; a list of one shape, with its length where that is fixed; or an object. */
export type Shape = "number" | "string" | "boolean" | "number?" | "string?" | [Shape] | [Shape, number] | { [field: string]: Shape };

/** The first place where `value` is not as `shape` says, as a path ("grupos.0.edad"); null when all is there. */
export function misfit(value: unknown, shape: Shape, at = ""): string | null {
  const wrong = at === "" ? "the file" : at;
  const inside = (key: string | number) => (at === "" ? `${key}` : `${at}.${key}`);
  if (typeof shape === "string") {
    if (shape.endsWith("?") && value === null) return null;
    return typeof value === shape.replace("?", "") ? null : wrong;
  }
  if (Array.isArray(shape)) {
    const [item, length] = shape;
    if (!Array.isArray(value) || (length !== undefined && value.length !== length)) return wrong;
    return value.map((v, i) => misfit(v, item, inside(i))).find((w) => w !== null) ?? null;
  }
  if (typeof value !== "object" || value === null) return wrong;
  const fields = value as Record<string, unknown>;
  return Object.entries(shape).map(([k, s]) => misfit(fields[k], s, inside(k))).find((w) => w !== null) ?? null;
}

/** Throws when the file is not as its shape says; called while a section is drawn, so its guard shows the message. */
export function requireShape(value: unknown, shape: Shape): void {
  const where = misfit(value, shape);
  if (where !== null) throw new Error(`a data file of another shape, at ${where}`);
}

const INTERVAL: Shape = ["number", 2];

export const BOARD_SHAPE: Shape = {
  nacional: { hogares: "number", hogares_emigrante: "number", porcentaje: "number" },
  cortes: ["number"],
  cerca_puntos: "number",
  departamentos: [
    {
      id: "number",
      nombre: "string",
      hogares: "number",
      hogares_emigrante: "number",
      porcentaje: "number",
      estado: "string",
      banda: "number",
    },
  ],
};

export const YEARS_SHAPE: Shape = {
  anios: ["string"],
  departamentos: [{ id: "number", conteos: ["number?"] }],
  nacional: ["number?"],
};

export const GAP_SHAPE: Shape = {
  nivel: "number",
  municipios: [{ id: "number", nombre: "string?", clase: "string?", prueba: "boolean" }],
  conteos: { more: "number", less: "number", none: "number", hidden: "number" },
};

export const MANIFEST_SHAPE: Shape = {
  departamentos: "number",
  periodos: ["string"],
  grupos: [{ sexo: "string", edad: "string", conteos: ["number?"] }],
  tamano: [{ banda: "string", con: ["number", 3], sin: ["number", 3] }],
};

export const DESK_SHAPE: Shape = {
  nota: "string",
  barras_fallidas: ["string"],
  respuestas: [
    {
      qid: "string",
      kind: "string",
      question: "string",
      run: "string",
      nota_editor: "string?",
      refused: "boolean",
      refusal_reason: "string?",
      closest_honest_answer: "string?",
      answer_short: "string",
      claims: [{ text: "string", citation_ids: ["string"] }],
      citations: [
        {
          id: "string",
          kind: "string",
          source: "string",
          locator: "string",
          page: "number?",
          crop: "string?",
          status: "string?",
        },
      ],
    },
  ],
};

export const FINDINGS_SHAPE: Shape = {
  tipos: {
    k: "number",
    estable: "boolean",
    municipios: "number",
    grupos: [{ tipo: "number", municipios: "number", cuota: "number", ic: INTERVAL }],
    diferencias: [{ entrada: "string", tipo_1: "number", tipo_2: "number" }],
    razon: { valor: "number", ic: INTERVAL },
  },
  se_sostiene: [
    {
      termino: "string",
      estimado: "number",
      ic: INTERVAL,
      razon_odds: "number",
      razon_odds_ic: INTERVAL,
      holm: "number",
      z_espacial: "number",
      z_espacial_knn5: "number",
      lecturas: INTERVAL,
    },
  ],
  prediccion: {
    modelos: "number",
    mejor: "string",
    mejora: "number",
    ic: INTERVAL,
    supera: "boolean",
    detecta: INTERVAL,
  },
  parte4: { eventos: "number", persona_anios: "number", ganador: "string", urbana_holm: "number" },
  remesas: { hogares_si: "number", hogares_no: "number", municipios: "number", municipios_mostrados: "number" },
  lectores: [{ lector: "string", celdas: "number", errores: "number", superior: "number" }],
};
