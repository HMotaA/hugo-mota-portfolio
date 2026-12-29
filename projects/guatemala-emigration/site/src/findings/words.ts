// Words for the short findings after the desk (M8, B-103 and B-104): every number and every verdict is computed here
// from data/hallazgos.json, so a changed report changes the words with it. A number the export already rounded to three
// significant digits is shown as stored, never rounded again (B-101a: rounding twice turned 3.05 into 3.03).
import type { Findings, FindingHolds } from "../data/types";

export const DOCS = "https://github.com/HMotaA/hugo-mota-portfolio/blob/feat/guatemala-emigration/projects/guatemala-emigration/docs";
export const HOLM_LEVEL = 0.05;
export const Z_95 = 1.96;
// The one row whose only input was outside the reading-error simulation (docs/results-part2.md, Reading error).
export const UNTESTED_READING = "emig_previa_1992_2002_pct";
// The two-type split found after publication, by size (docs/results-part3-municipios.md, "Corrected on 2026-12-26").
export const BETTER_SPLIT = [95, 171];
// The pre-registered reading bar (docs/prereg-extraction.md, H1): error at most 0.5%, upper bound at most 1.0%.
export const READ_BAR = { error: 0.005, upper: 0.01 };

export const INPUT_WORDS: Record<string, string> = {
  Services: "services",
  Housing: "poor housing",
  Education: "education",
  Farm: "farm work",
  Labour: "labour-market activity",
  Age: "large households with few adults aged 18 to 59",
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
  a: "the national mean",
  c: "the model with levels for departments and neighbours",
  d: "gradient boosting",
  e: "a flexible curve model (a Gaussian process)",
  e_lineal: "a straight line on earlier emigration plus flexible corrections (a Gaussian process)",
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

/** On how many of the two neighbour graphs (Delaunay, k = 5) the row keeps its signal once a spatial term is added. */
export function graphsHeld(r: FindingHolds): number {
  return [r.z_espacial, r.z_espacial_knn5].filter((z) => Math.abs(z) >= Z_95).length;
}

/** The spatial check in words: "holds", "holds one way of the two" or "loses its signal". */
export function spatialWords(r: FindingHolds): string {
  return ["loses its signal", "holds one way of the two", "holds"][graphsHeld(r)] ?? "";
}

/** The reading-error check in words; earlier emigration comes from a table the simulation left out. A row held in every
 * simulation because none of them changed a model input, so no model was fitted again (docs/results-error-budget.md). */
export function readingWords(r: FindingHolds): string {
  if (r.termino === UNTESTED_READING) return "not tested: its table was left out";
  if (r.lecturas[0] === r.lecturas[1]) return `none of ${r.lecturas[1]} simulations changed an input`;
  return `held in ${r.lecturas[0]} of ${r.lecturas[1]} simulated readings`;
}

/** Whether a stable row survives both later checks: Holm across the 12 coefficients and the spatial term, twice. */
export function holdsEverywhere(r: FindingHolds): boolean {
  return r.holm < HOLM_LEVEL && graphsHeld(r) === 2;
}

/** The line under the table: which rows hold under every check in it, named in table order. */
export function everyCheckLine(rows: FindingHolds[]): string {
  const names = rows.filter(holdsEverywhere).map((r) => (HOLDS_WORDS[r.termino] ?? r.termino).split(",")[0] ?? "");
  if (names.length === 0) return "None of them passes this table's checks.";
  if (names.length === 1) return `Only ${(names[0] ?? "").toLowerCase()} passes this table's checks; it fails the stricter one below.`;
  return `${names.join(", ")} pass this table's checks; none passes the stricter one below.`;
}

/** The urban share in Part 4's model of people: it passes Holm only if the association is the same everywhere. */
export function urbanPeopleLine(p: Findings["parte4"]): string {
  const verdict = p.urbana_holm < HOLM_LEVEL ? "passes" : "does not pass";
  return `In the study's later model, of people leaving year by year, urban share points the same way. That is another question on the same census, not a second confirmation. It ${verdict} the correction for many tests (p = ${p.urbana_holm.toPrecision(1)}) if the association is the same in every department, which is doubtful. If it may differ, the odds ratio is 0.78 (0.60 to 1.02) and it does not pass.`;
}

/** The odds ratio and its interval as stored: "0.746 (0.649 to 0.858)". */
export function oddsWords(r: FindingHolds): string {
  const [lo, hi] = r.razon_odds_ic;
  return `${r.razon_odds} (${lo} to ${hi})`;
}

const count = new Intl.NumberFormat("en-US");

/** The types finding's title, from the pre-registered verdict. */
export function typesTitle(f: Findings["tipos"]): string {
  return f.estable ? "Kinds of municipality" : "No stable types of municipality";
}

/** The types finding: the verdict and the shares by type, their ratio, then the inputs that set them apart. */
export function typesLines(f: Findings["tipos"]): [string, string, string] {
  const byShare = [...f.grupos].sort((a, b) => b.cuota - a.cuota);
  const shares = byShare
    .map((g) => `type ${g.tipo} (${g.municipios} municipalities): ${storedPct(g.cuota)}`)
    .join("; ");
  const grade = f.estable
    ? `The ${f.municipios} municipalities in the 18 departments used to build the models fall into ${f.k} types by their 2002 conditions, stable by the rule written before the results.`
    : `The ${f.municipios} municipalities in the 18 departments used to build the models do not fall into stable types: no number of types, by their 2002 conditions, passes the rule written before the results. A split into ${f.k} types comes back well in only about half of the resamples (repeats on data drawn again), and finer splits fit better but come back less well than the rule asks, so it is shown only as a rough split.`;
  // After the published split's shares, so nobody reads those as the better split's.
  const better = ` A better-fitting split, ${BETTER_SPLIT.join(" and ")} municipalities, is not stable either.`;
  const lead = `${grade} Households with someone who left in 2008–2018: ${shares}.${f.estable ? "" : better}`;
  const [low, high] = f.razon.ic;
  const reading = low <= 1 && high >= 1 ? "so the data cannot rule out no gap" : "so chance alone is an unlikely explanation";
  const ratio = `Type 2's share is ${f.razon.valor} times type 1's. With whole departments resampled (computed after the results), the 95% interval is ${low} to ${high}, ${reading}. The types change when some departments are left out, so the size of the gap should not be read.`;
  const diffs = f.diferencias
    .map((d) => `${INPUT_WORDS[d.entrada] ?? d.entrada} (${signed(d.tipo_2)} against ${signed(d.tipo_1)} standard deviations)`)
    .join(", ");
  const apart = `Type 2 differs from type 1 most in ${diffs}.`;
  return [lead, ratio, apart];
}

/** The prediction finding: whether any model did detectably better than the baseline, the best gain, and the gain the rule could detect. */
export function predictionLines(p: Findings["prediccion"]): [string, string, string] {
  const verdict = p.supera
    ? `At least one of the ${p.modelos} models predicted detectably better than the baseline, the department's 1992–2002 emigration alone.`
    : `None of the ${p.modelos} models predicted detectably better than the baseline, the department's 1992–2002 emigration alone.`;
  const best = `The best, ${MODEL_WORDS[p.mejor] ?? p.mejor}, had an estimated gain in mean absolute error of ${signed(p.mejora)} percentage points (95% interval ${signed(p.ic[0])} to ${signed(p.ic[1])}); the rule needed at least 0.5 with the interval above zero.`;
  const [least, most] = p.detecta;
  const power = `With 18 departments, a gain had to be at least ${least.toFixed(2)} to ${most.toFixed(2)} points, depending on the model, to be found 4 times in 5 (computed after the results). A smaller gain could exist and go unseen.`;
  return [verdict, best, power];
}

/** The Part 4 finding: the yearly rate of leaving in 2008–2017 with its counts, then how far the rates by trait go. */
export function part4Lines(p: Findings["parte4"]): [string, string] {
  const rate = pct(p.eventos / p.persona_anios);
  return [
    `Among people aged 10 to 59 in the 18 departments used to build the models, about ${rate} a year left in 2008–2017 and were still abroad in 2018, as households listed them: ${count.format(p.eventos)} departures in ${count.format(p.persona_anios)} person-years (one person followed for one year). The true rate is probably higher.`,
    `The yearly rates by trait, in the linked document, come from a ${WINNER_WORDS[p.ganador] ?? p.ganador}. Their published intervals are too narrow: in simulations they held the true rate about 70% to 80% of the time, not 95%, and 43% for departments like these when a few places are extreme (computed after). It was the only model whose rates met the limits for matching the observed ones (calibration), but the steps behind that test were later judged too noisy, so it does not show that the others predict worse. The step that turns scores into rates was changed after the results were seen; both versions are published.`,
  ];
}

/** The remittance finding: the national share, its base, and how many municipalities are published. */
export function remittanceLine(r: Findings["remesas"]): string {
  const base = r.hogares_si + r.hogares_no;
  return `${pct(r.hogares_si / base)} of households reported receiving remittances regularly in 2018: ${count.format(r.hogares_si)} of the ${count.format(base)} that answered. Municipal shares pass the rule on small numbers and are published in ${r.municipios_mostrados} of ${r.municipios} municipalities. Measured in 2018, so this is described, never used as an input.`;
}

/** The 2002 readers finding: each reader's error with its upper bound, then whether any meets the bar alone. */
export function readerLines(readers: Findings["lectores"]): [string, string] {
  const each = readers
    .map((r) => `${READER_WORDS[r.lector] ?? r.lector} misread ${count.format(r.errores)} of ${count.format(r.celdas)} sampled cells from columns that already added up (${pct(r.errores / r.celdas)}, upper bound ${storedPct(r.superior)})`)
    .join("; ");
  const meets = readers.filter((r) => r.errores / r.celdas <= READ_BAR.error && r.superior <= READ_BAR.upper).length;
  const bar =
    meets === 0
      ? "Neither meets the bar set before the results on its own (error at most 0.5%, upper bound at most 1.0%), so neither is used alone: the values are checked against the report's printed totals, which can't catch misreads that cancel out."
      : `${meets} of ${readers.length} meet the bar set before the results on their own (error at most 0.5%, upper bound at most 1.0%).`;
  return [`Two AI readers read the scanned 2002 report cell by cell. ${each}.`, bar];
}
