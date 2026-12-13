/** Chapter 6's words and pure helpers: the 2010 rule lines written from the data (so a verdict can never drift from
 * its numbers), the AI layer's table and value line, and the charts' scales and marks. Words from story.json. */
import story from "../content/story.json";
import type { EvidenceDoc } from "../data/schema-types";

export type System = EvidenceDoc["e8"]["systems"][number];
export type SystemId = System["id"];
export type Cell = EvidenceDoc["ai_layer"]["cells"][number];

export const WORDS = story.trust;
export const SYSTEM_ORDER: readonly SystemId[] = ["forest", "types", "forest_types"];
/** Each system's mark: a shape (so identity never rests on colour) and a token colour. */
export const MARK: Record<SystemId, { shape: "circle" | "square" | "triangle"; color: string }> = {
  forest: { shape: "circle", color: "var(--star)" },
  types: { shape: "square", color: "var(--dust)" },
  forest_types: { shape: "triangle", color: "var(--accent)" },
};

/** A share as a whole percentage: 0.4528 -> "45%". */
export function pct(x: number): string {
  return `${Math.round(x * 100)}%`;
}

/** A gap in points with a true minus sign and one decimal: -0.0686 -> "−6.9 points". */
export function points(x: number): string {
  const v = (x * 100).toFixed(1);
  return `${v.startsWith("-") ? `−${v.slice(1)}` : `+${v}`} points`;
}

export function systemName(id: SystemId): string {
  return WORDS.systems[id];
}

function byId(doc: EvidenceDoc, id: SystemId): System {
  const s = doc.e8.systems.find((x) => x.id === id);
  if (!s) throw new Error(`evidence.json has no system ${id}`);
  return s;
}

/** Each scored type's error in points of share (absolute), largest first: the median alone can hide a large miss. */
export function typeErrors(doc: EvidenceDoc, s: System): number[] {
  const observed = new Map(doc.e8.types_scored.map((t) => [t.type_id, t.observed]));
  return s.per_type
    .filter((p) => observed.has(p.type_id))
    .map((p) => Math.abs(p.predicted - (observed.get(p.type_id) ?? 0)))
    .sort((a, b) => b - a);
}

/** ", but 2 of 8 types were off by more than 10 points (up to 12.1 points)", or "" when none was. */
export function bigErrorsClause(errors: readonly number[]): string {
  const big = errors.filter((e) => e > 0.1);
  if (big.length === 0) return "";
  return `, but ${big.length} of ${errors.length} types were off by more than 10 points (up to ${((big[0] ?? 0) * 100).toFixed(1)} points)`;
}

export interface RuleLine {
  rule: string;
  /** null for a result that is not a pass/miss rule (which system came closest). */
  passes: boolean | null;
  text: string;
}

/** The four rule lines for the algorithm, pass or miss first, each sentence built from the numbers. */
export function ruleLines(doc: EvidenceDoc): RuleLine[] {
  const f = byId(doc, "forest");
  const t = byId(doc, "types");
  const ft = byId(doc, "forest_types");
  const close = (s: System) => s.level_label !== "Miss";
  const [lo, hi] = f.gap_95;
  return [
    {
      rule: "Level",
      passes: close(f),
      text:
        `${close(f) ? "Close enough" : "Missed"}: the algorithm predicted ${pct(f.predicted)} against the real ` +
        `${pct(doc.e8.observed)} (${points(f.gap)}; range ${points(lo ?? 0)} to ${points(hi ?? 0)}). ` +
        `With the types: ${close(ft) ? "close enough" : "missed"} (${pct(ft.predicted)}). ` +
        `The ten types alone: ${close(t) ? "close enough" : "missed"} (${pct(t.predicted)}).`,
    },
    {
      rule: "Ranking",
      passes: f.auc_passes,
      text:
        `${f.auc_passes ? "Reached" : "Missed"} the 0.70 bar: ${f.auc.toFixed(3)} (with the types, ` +
        `${ft.auc.toFixed(3)}). 0.5 is a coin toss; 1 is perfect.`,
    },
    {
      rule: "Type order",
      passes: f.spearman_passes,
      text:
        `${f.spearman_passes ? "Reached" : "Missed"} the 0.8 bar for the order of the types (${f.spearman.toFixed(2)}). ` +
        `Its middle error per type was ${(f.median_error * 100).toFixed(1)} points (${f.median_error_passes ? "under" : "over"} ` +
        `the 10-point bar)${bigErrorsClause(typeErrors(doc, f))}.`,
    },
    {
      rule: "Closest overall",
      passes: null,
      text: `${systemName(doc.e8.closest)}, with ${doc.e8.closest_vs_forest} from the algorithm alone.`,
    },
  ];
}

/** The AI table's rows, in the plan's order, with plain words for the two calls. */
export function cellRows(cells: readonly Cell[]): { called: string; happened: string; n: number; disagreed: string }[] {
  return cells.map((c) => ({
    called: c.forest_call === "likely" ? "Likely" : "Unlikely",
    happened: c.outcome === "yes" ? "Said yes" : "Said no",
    n: c.n,
    disagreed: `${c.disagreed} ${c.forest_call === "likely" ? "doubted it" : "leaned yes"}`,
  }));
}

/** "Cases worth a second look", from the two cells where the algorithm failed. */
export function secondLookLine(cells: readonly Cell[]): string {
  const wrongYes = cells.find((c) => c.forest_call === "likely" && c.outcome === "no");
  const wrongNo = cells.find((c) => c.forest_call === "unlikely" && c.outcome === "yes");
  if (!wrongYes || !wrongNo) return "";
  return (
    `Cases worth a second look. ${wrongYes.disagreed} of the ${wrongYes.n} customers the algorithm wrongly called ` +
    `likely had a persona with a doubt and a reason; ${wrongNo.disagreed} of the ${wrongNo.n} it wrongly called ` +
    `unlikely had a persona leaning yes.`
  );
}

export function combinedLine(combined: EvidenceDoc["ai_layer"]["combined"]): string {
  return WORDS.ai_combined.replace("{predicted}", pct(combined.predicted)).replace("{observed}", pct(combined.observed));
}

/** Where a share (0-1) sits on a chart axis of the given width, after a left margin. */
export function xAt(share: number, left: number, width: number): number {
  return left + Math.min(1, Math.max(0, share)) * width;
}

/** An SVG path for a mark of the given shape and size, centred on (x, y). */
export function markPath(shape: "circle" | "square" | "triangle", x: number, y: number, r: number): string {
  if (shape === "square") return `M${x - r},${y - r}h${2 * r}v${2 * r}h${-2 * r}Z`;
  if (shape === "triangle") return `M${x},${y - r * 1.2}L${x + r * 1.1},${y + r * 0.8}L${x - r * 1.1},${y + r * 0.8}Z`;
  return `M${x - r},${y}a${r},${r} 0 1,0 ${2 * r},0a${r},${r} 0 1,0 ${-2 * r},0`;
}

/** A share with one decimal: 0.0913 -> "9.1%". */
export function pct1(x: number): string {
  return `${(x * 100).toFixed(1)}%`;
}

/** E1's three rule lines, pass or miss first. */
export function e1Lines(e1: EvidenceDoc["e1"]): RuleLine[] {
  const [lo, hi] = e1.auc_95;
  return [
    { rule: "Ranking", passes: e1.auc_passes,
      text: `${e1.auc_passes ? "Reached" : "Missed"} the 0.70 bar: ${e1.auc.toFixed(3)} (range ${(lo ?? 0).toFixed(3)} to ${(hi ?? 0).toFixed(3)}).` },
    { rule: "Level", passes: e1.level_passes,
      text: `${e1.level_passes ? "Within" : "Outside"} 2 points: predicted ${pct1(e1.predicted)} against the real ${pct1(e1.observed)}.` },
    { rule: "Calibration", passes: e1.calibration_passes,
      text: `${e1.calibration_passes ? "Every" : "Not every"} tenth of customers within 5 points of its prediction.` },
  ];
}
