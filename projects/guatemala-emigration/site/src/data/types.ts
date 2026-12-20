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
  municipios: { id: number; clase: GapClass | null; prueba: boolean }[];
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
