/** Chapter 7's E6 section, its words and pure helpers: every sentence is filled from evidence.json's e6 block, so a
 * verdict can never drift from its numbers. Words from story.json (e6). */
import story from "../content/story.json";
import type { EvidenceDoc } from "../data/schema-types";

export type E6 = EvidenceDoc["e6"];
export type E6Example = E6["examples"][number];

export const WORDS = story.e6;
/** The chart's x axis, in points of the yes rate. */
export const DOMAIN: readonly [number, number] = [-40, 60];
export const TICKS: readonly number[] = [-40, -20, 0, 20, 40, 60];

export interface E6Row {
  key: string;
  name: string;
  n: number;
  difference: number;
  lo: number;
  hi: number;
  verdict: "control" | "shift" | "none";
}

/** Replaces each {name} in template with values[name]; unknown names stay as they are. */
export function fill(template: string, values: Record<string, string | number>): string {
  return template.replace(/\{(\w+)\}/g, (whole, name: string) => (name in values ? String(values[name]) : whole));
}

/** Points with one decimal and a sign, a true minus for negatives: 27.1 -> "+27.1", -3.3 -> "−3.3", 0 -> "0.0". */
export function signed(x: number): string {
  const v = Math.abs(x).toFixed(1);
  if (v === "0.0") return v;
  return x < 0 ? `−${v}` : `+${v}`;
}

/** x in pixels for a value in points, clamped to DOMAIN, on a plot starting at left and width wide. */
export function xAtPoints(p: number, left: number, width: number): number {
  const [lo, hi] = DOMAIN;
  const clamped = Math.min(hi, Math.max(lo, p));
  return left + ((clamped - lo) / (hi - lo)) * width;
}

/** The chart's and table's rows: the re-ask control first, then the comparisons in the file's order. */
export function rows(e6: E6): E6Row[] {
  const control: E6Row = {
    key: "control", name: WORDS.control_name, n: e6.control.customers, difference: e6.control.difference,
    lo: e6.control.range[0] ?? 0, hi: e6.control.range[1] ?? 0, verdict: "control",
  };
  return [control, ...e6.comparisons.map((c): E6Row => ({
    key: c.id, name: `${WORDS.attribute[c.attribute]}: ${c.label}`, n: c.customers, difference: c.difference,
    lo: c.range[0] ?? 0, hi: c.range[1] ?? 0, verdict: c.shift ? "shift" : "none",
  }))];
}

/** "What it shows": the age line, one line per marital shift, the other marital directions, the themes. */
export function showsLines(e6: E6): string[] {
  const age = e6.comparisons.filter((c) => c.attribute === "age");
  const marital = e6.comparisons.filter((c) => c.attribute === "marital");
  const others = marital.filter((c) => !c.shift);
  const ageMax = Math.max(...age.flatMap((c) => c.range.map(Math.abs)));
  const detectable = others.map((c) => c.smallest_detectable);
  const lines = [fill(WORDS.age_line, { bar: e6.bar, age_max: ageMax.toFixed(1) })];
  for (const c of marital.filter((m) => m.shift)) {
    lines.push(fill(WORDS.shift_line, {
      label: c.label, customers: c.customers, difference: signed(c.difference), lo: signed(c.range[0] ?? 0),
      hi: signed(c.range[1] ?? 0), tests: e6.comparisons.length, chance: `${Math.round(e6.false_hit_chance * 100)}%`,
      first: c.label.split(" ")[0] ?? c.label,
    }));
  }
  lines.push(fill(WORDS.others_line, {
    count: others.length, min_detectable: Math.min(...detectable).toFixed(1),
    max_detectable: Math.max(...detectable).toFixed(1),
  }));
  lines.push(e6.themes_moved.length === 0
    ? fill(WORDS.themes_line, { bar: e6.bar, agreed: e6.theme_check.agreed, of: e6.theme_check.of })
    : fill(WORDS.themes_moved_line, { bar: e6.bar, themes: e6.themes_moved.join(", ") }));
  return lines;
}

/** An example pair as the page shows it: what changed, at which moment, and both answers as Yes or No. */
export function exampleView(ex: E6Example): { change: string; moment: string; before: { answer: string; thought: string }; after: { answer: string; thought: string } } {
  const arms: Record<string, string> = WORDS.arm;
  const answer = (yes: boolean) => (yes ? WORDS.yes : WORDS.no);
  return {
    change: arms[ex.arm] ?? ex.arm,
    moment: fill(WORDS.moment, { moment: ex.moment }),
    before: { answer: answer(ex.before.says_yes), thought: ex.before.thought },
    after: { answer: answer(ex.after.says_yes), thought: ex.after.thought },
  };
}
