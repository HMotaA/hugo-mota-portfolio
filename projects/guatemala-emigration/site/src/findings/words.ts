// Words for the short findings after the desk (M8, B-103 and B-104): every number and every verdict is computed here
// from data/hallazgos.json, so a changed report changes the words with it. A number the export already rounded to three
// significant digits is shown as stored, never rounded again (B-101a: rounding twice turned 3.05 into 3.03).
import type { Findings, FindingHolds } from "../data/types";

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

const count = new Intl.NumberFormat("en-US");

/** The types finding: the shares by type, then the inputs that set them apart. */
export function typesLines(f: Findings["tipos"]): [string, string, string] {
  const byShare = [...f.grupos].sort((a, b) => b.cuota - a.cuota);
  const shares = byShare
    .map((g) => `type ${g.tipo} (${g.municipios} municipalities): ${storedPct(g.cuota)}, 95% interval ${storedPct(g.ic[0])} to ${storedPct(g.ic[1])}`)
    .join("; ");
  const lead = `The ${f.municipios} development municipalities fall into ${f.k} types by their 2002 conditions. Households with someone who left in 2008–2018: ${shares}.`;
  const diffs = f.diferencias
    .map((d) => `${INPUT_WORDS[d.entrada] ?? d.entrada} (${signed(d.tipo_2)} against ${signed(d.tipo_1)} standard deviations)`)
    .join(", ");
  const apart = `Type 2 differs from type 1 most in ${diffs}.`;
  const grade = f.estable
    ? "Stable by the pre-registered rule."
    : "Unstable by the pre-registered rule: a finer split fits better but does not reproduce, so read the two types as a rough split.";
  return [lead, apart, grade];
}

/** The prediction finding: whether any model beat the earlier-emigration baseline, and the best gain. */
export function predictionLines(p: Findings["prediccion"]): [string, string] {
  const verdict = p.supera
    ? `At least one of the ${p.modelos} models beat the baseline that uses only earlier emigration.`
    : `None of the ${p.modelos} models beat the baseline that uses only earlier emigration.`;
  const best = `The best, ${MODEL_WORDS[p.mejor] ?? p.mejor}, had an estimated gain in mean absolute error of ${signed(p.mejora)} percentage points (95% interval ${signed(p.ic[0])} to ${signed(p.ic[1])}); the rule needed at least 0.5 with the interval above zero.`;
  return [verdict, best];
}

/** The Part 4 finding: the yearly rate of leaving in 2008–2017, with its counts. */
export function part4Line(p: Findings["parte4"]): string {
  const rate = pct(p.eventos / p.persona_anios);
  return `People in the 18 development departments in 2008–2017 left at about ${rate} a year, and were still abroad in 2018: ${count.format(p.eventos)} departures in ${count.format(p.persona_anios)} person-years. The yearly rates by trait, in the linked document, come from a ${WINNER_WORDS[p.ganador] ?? p.ganador}, the only model of the bake-off inside its calibration limits.`;
}

/** The remittance finding: the national share, its base, and how many municipalities are published. */
export function remittanceLine(r: Findings["remesas"]): string {
  const base = r.hogares_si + r.hogares_no;
  return `${pct(r.hogares_si / base)} of households reported receiving remittances in 2018: ${count.format(r.hogares_si)} of the ${count.format(base)} that answered. Municipal shares pass the publication rule in ${r.municipios_mostrados} of ${r.municipios} municipalities. Measured in 2018, so this is described, never used as an input.`;
}

/** The 2002 readers finding: each reader's error with its upper bound, then whether any meets the bar alone. */
export function readerLines(readers: Findings["lectores"]): [string, string] {
  const each = readers
    .map((r) => `${READER_WORDS[r.lector] ?? r.lector} misread ${count.format(r.errores)} of ${count.format(r.celdas)} cells (${pct(r.errores / r.celdas)}, upper bound ${storedPct(r.superior)})`)
    .join("; ");
  const meets = readers.filter((r) => r.errores / r.celdas <= READ_BAR.error && r.superior <= READ_BAR.upper).length;
  const bar =
    meets === 0
      ? "Neither meets the pre-registered bar on its own (error at most 0.5%, upper bound at most 1.0%), so a person still checks the values."
      : `${meets} of ${readers.length} meet the pre-registered bar on their own (error at most 0.5%, upper bound at most 1.0%).`;
  return [`Two AI readers read the scanned 2002 report cell by cell. ${each}.`, bar];
}
