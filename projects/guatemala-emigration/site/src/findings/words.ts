// Words for the short findings after the desk (M8, B-103 and B-104): every number and every verdict is computed here
// from data/hallazgos.json, so a changed report changes the words with it. A number the export already rounded to three
// significant digits is shown as stored, never rounded again (B-101a: rounding twice turned 3.05 into 3.03).
import type { FindingHolds } from "../data/types";

export const DOCS = "https://github.com/HMotaA/hugo-mota-portfolio/blob/feat/guatemala-emigration/projects/guatemala-emigration/docs";
export const HOLM_LEVEL = 0.05;
export const Z_95 = 1.96;
// The pre-registered reading bar (docs/prereg-extraction.md, H1): error at most 0.5%, upper bound at most 1.0%.
export const READ_BAR = { error: 0.005, upper: 0.01 };

export const INPUT_WORDS: Record<string, string> = {
  Services: "services",
  Housing: "poor housing",
  Education: "education",
  Farm: "farm work",
  Labour: "labour-market activity",
  Age: "household size",
  Urban__urbana: "urban share",
  Identity__maya: "Maya share",
  Identity__idioma_maya: "Mayan-language share",
  dist_capital_km: "distance to the capital",
  dist_frontera_mx_km: "distance to the Mexican border",
};
export const HOLDS_WORDS: Record<string, string> = {
  Urban__urbana: "Urban share, within departments",
  emig_previa_1992_2002_pct: "Earlier emigration 1992–2002, between the 18 departments",
  Education: "Education, within departments",
  dist_frontera_mx_km: "Distance to the Mexican border, within departments",
};
export const MODEL_WORDS: Record<string, string> = {
  a: "the national mean (a)",
  c: "the multilevel model with a spatial term (c)",
  d: "gradient boosting (d)",
  e: "the Gaussian process (e)",
  e_lineal: "the Gaussian process with earlier emigration as its linear mean (e)",
};
export const WINNER_WORDS: Record<string, string> = {
  logistica: "logistic regression",
  boosting: "gradient boosting",
  mlp: "the neural-network ensemble",
};
export const READER_WORDS: Record<string, string> = { qwen: "Qwen", claude_blind: "Claude (reading blind)" };

/** A rate computed here from two counts, as a percent with two decimals: 126202 / 78047224 gives "0.16%". */
export function pct(x: number): string {
  return `${(x * 100).toFixed(2)}%`;
}

/** A stored share (three significant digits) as a percent with the same digits: 0.0603 gives "6.03%". */
export function storedPct(x: number): string {
  return `${(x * 100).toPrecision(3)}%`;
}

/** A stored number as written, with a sign and a true minus sign: -0.135 gives "−0.135", 1.15 gives "+1.15". */
export function signed(x: number): string {
  return `${x < 0 ? "−" : "+"}${Math.abs(x)}`;
}

/** Whether a stable row survives both later checks: Holm across the 12 coefficients and the spatial term. */
export function holdsEverywhere(r: FindingHolds): boolean {
  return r.holm < HOLM_LEVEL && Math.abs(r.z_espacial) >= Z_95;
}

/** The line under the table: which rows hold under every check, named in table order. */
export function everyCheckLine(rows: FindingHolds[]): string {
  const names = rows.filter(holdsEverywhere).map((r) => (HOLDS_WORDS[r.termino] ?? r.termino).split(",")[0] ?? "");
  if (names.length === 0) return "None of them holds under every check.";
  if (names.length === 1) return `Only ${(names[0] ?? "").toLowerCase()} holds under every check.`;
  return `${names.join(", ")} hold under every check.`;
}

/** The odds ratio and its interval as stored: "0.746 (0.649 to 0.858)". */
export function oddsWords(r: FindingHolds): string {
  const [lo, hi] = r.razon_odds_ic;
  return `${r.razon_odds} (${lo} to ${hi})`;
}
