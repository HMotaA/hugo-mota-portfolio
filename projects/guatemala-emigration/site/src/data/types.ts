// Shapes of the site data written by `make site-data` (site/schemas/*.schema.json).
export type Estado = "above" | "near" | "below";

export interface BoardRow {
  id: number;
  nombre: string;
  hogares: number;
  hogares_emigrante: number;
  porcentaje: number;
  estado: Estado;
  banda: number;
}

export interface Board {
  nacional: { hogares: number; hogares_emigrante: number; porcentaje: number };
  cortes: number[];
  cerca_puntos: number;
  departamentos: BoardRow[];
}

export interface Years {
  anios: string[];
  departamentos: { id: number; conteos: (number | null)[] }[];
  nacional: (number | null)[];
}

export type GapClass = "more" | "less" | "none";

export interface Gap {
  nivel: number;
  /** nombre only where clase is more or less; a hidden municipality is never named. */
  municipios: { id: number; nombre: string | null; clase: GapClass | null; prueba: boolean }[];
  conteos: { more: number; less: number; none: number; hidden: number };
}

export interface ManifestGroup {
  sexo: "hombre" | "mujer";
  edad: string;
  conteos: (number | null)[];
}

export interface SizeRow {
  banda: string;
  con: number[];
  sin: number[];
}

export interface Manifest {
  departamentos: number;
  periodos: string[];
  grupos: ManifestGroup[];
  tamano: SizeRow[];
}

export interface DeskClaim {
  text: string;
  citation_ids: string[];
}

export interface DeskCitation {
  id: string;
  kind: "table_row" | "scan_cell" | "doc_section";
  source: string;
  locator: string;
  page: number | null;
  crop: string | null;
  status: string | null;
}

export interface DeskAnswer {
  qid: string;
  kind: string;
  question: string;
  run: string;
  nota_editor: string | null;
  refused: boolean;
  refusal_reason: string | null;
  closest_honest_answer: string | null;
  answer_short: string;
  claims: DeskClaim[];
  citations: DeskCitation[];
}

export interface Desk {
  nota: string;
  barras_fallidas: string[];
  respuestas: DeskAnswer[];
}

export interface FindingType {
  tipo: number;
  municipios: number;
  cuota: number;
  ic: [number, number];
}

export interface FindingHolds {
  termino: string;
  estimado: number;
  ic: [number, number];
  razon_odds: number;
  razon_odds_ic: [number, number];
  holm: number;
  z_espacial: number;
  z_espacial_knn5: number;
  lecturas: [number, number];
}

export interface FindingReader {
  lector: string;
  celdas: number;
  errores: number;
  superior: number;
}

export interface Findings {
  tipos: {
    k: number;
    estable: boolean;
    municipios: number;
    grupos: FindingType[];
    diferencias: { entrada: string; tipo_1: number; tipo_2: number }[];
    razon: { valor: number; ic: [number, number]; departamentos: [number, number] };
  };
  se_sostiene: FindingHolds[];
  prediccion: { modelos: number; mejor: string; mejora: number; ic: [number, number]; supera: boolean; detecta: [number, number] };
  parte4: { eventos: number; persona_anios: number; ganador: string; urbana_holm: number };
  remesas: { hogares_si: number; hogares_no: number; municipios: number; municipios_mostrados: number };
  lectores: FindingReader[];
}
