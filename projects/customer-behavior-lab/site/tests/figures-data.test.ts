/** The figures the seven chapters show, each checked against the file it comes from (2026-12-19). Before this file,
 * copy_numbers_check.py found 35 of 384 shown figures asserted by no test (site, e2e and Python tests read), and the
 * review of the already-counted headline figures found four checked only as copy or through a formatter given
 * hand-typed inputs (last block). Where another path to the same number exists, the test takes it: the raw report a
 * site file was copied from, the 2010 predictions CSV, a recount of cells or hand-check rows, or the engine's rates
 * summed here rather than in the component. The page side (each chapter shows these literals) is e2e/figures.spec.ts. */
import { readFileSync } from "node:fs";
import { describe, expect, test } from "vitest";
import engineJson from "../public/data/v1/engine.json";
import evidence from "../public/data/v1/evidence.json";
import persona from "../public/data/v1/persona.json";
import types from "../public/data/v1/types.json";
import modelCard from "../src/content/model-card.json";
import type { EngineDoc } from "../src/data/schema-types";
import { fanSlice, offerIndex } from "../src/engine/acceptance";
import { runEngine } from "../src/engine/run";

const doc = engineJson as unknown as EngineDoc;
// Python writes NaN where a value is undefined (data_quality.json); JSON has no NaN, so it is read as null.
const report = (path: string): unknown => JSON.parse(readFileSync(`../${path}`, "utf8").replace(/\bNaN\b/g, "null"));
/** The value at a path of keys in a parsed report. */
const dig = (tree: unknown, ...keys: (string | number)[]): unknown =>
  keys.reduce<unknown>((o, k) => (o as Record<string | number, unknown> | undefined)?.[k], tree);
const num = (tree: unknown, ...keys: (string | number)[]) => dig(tree, ...keys) as number;
const whole = (share: number) => Math.round(share * 100);
const oneDecimal = (x: number) => Math.round(x * 10) / 10;
const points = (share: number) => oneDecimal(share * 100);
/** A CSV with quoted fields (commas and doubled quotes inside quotes), one record per line. */
const csvRows = (path: string): Record<string, string>[] => {
  const split = (line: string) => {
    const out: string[] = [];
    let cur = "";
    let quoted = false;
    for (let i = 0; i < line.length; i++) {
      const ch = line[i];
      if (quoted && ch === '"' && line[i + 1] === '"') { cur += '"'; i++; }
      else if (ch === '"') quoted = !quoted;
      else if (ch === "," && !quoted) { out.push(cur); cur = ""; }
      else cur += ch;
    }
    out.push(cur);
    return out;
  };
  const [head, ...rows] = readFileSync(`../${path}`, "utf8").trim().split("\n");
  const cols = split(head ?? "");
  return rows.map((r) => Object.fromEntries(split(r).map((v, i) => [cols[i], v])));
};
const typeIndex = (name: string) => types.types.findIndex((t) => t.name === name);

describe("chapter 6: did the algorithm hold up in 2010", () => {
  const result = report("reports/e8/result_2010.json");
  const [forest, typesOnly, forestTypes] = evidence.e8.systems;

  test("the site's copy of the 2010 result equals the report it came from", () => {
    expect(forest?.gap).toBe(num(result, "systems", "forest", "level", "gap"));
    expect(forest?.auc).toBe(num(result, "systems", "forest", "ranking", "auc"));
    expect(forest?.spearman).toBe(num(result, "systems", "forest", "per_type", "spearman"));
    expect(forest?.median_error).toBe(num(result, "systems", "forest", "per_type", "median_abs_error"));
    expect(evidence.ai_layer.cells).toEqual(dig(report("reports/e8/ai_layer_2010.json"), "cells"));
  });

  test("level: range −8.9 to −4.9 points; the ten types alone 26%", () => {
    const range = (dig(result, "systems", "forest", "level", "gap_95") as number[]).map(points);
    expect(range).toEqual([-8.9, -4.9]);
    expect(whole(typesOnly?.predicted ?? 0)).toBe(26);
  });

  test("the predicted shares, recomputed from the 2058 rows of the 2010 predictions CSV", () => {
    const rows = csvRows("reports/e8/predictions_2010.csv");
    expect(rows.length).toBe(2058);
    const mean = (col: string) => rows.reduce((s, r) => s + Number(r[col]), 0) / rows.length;
    expect(whole(mean("forest"))).toBe(45);
    expect(whole(mean("types"))).toBe(26);
    expect(whole(mean("forest_ai"))).toBe(38);
    expect(whole(evidence.ai_layer.combined.predicted)).toBe(38);
  });

  test("ranking 0.690 with the types; type order 0.19; middle error 2.4 points", () => {
    expect((forestTypes?.auc ?? 0).toFixed(3)).toBe("0.690");
    expect((forest?.spearman ?? 0).toFixed(2)).toBe("0.19");
    expect(points(forest?.median_error ?? 0)).toBe(2.4);
  });

  test("second look: 120 of the 169 wrongly called likely, 80 of the 565 wrongly called unlikely; 78% and 71% doubted", () => {
    const cell = (call: string, outcome: string) =>
      evidence.ai_layer.cells.find((c) => c.forest_call === call && c.outcome === outcome);
    const wrongLikely = cell("likely", "no");
    const wrongUnlikely = cell("unlikely", "yes");
    const rightLikely = cell("likely", "yes");
    expect([wrongLikely?.disagreed, wrongLikely?.n]).toEqual([120, 169]);
    expect([wrongUnlikely?.disagreed, wrongUnlikely?.n]).toEqual([80, 565]);
    expect(whole((rightLikely?.disagreed ?? 0) / (rightLikely?.n ?? 1))).toBe(78);
    expect(whole(120 / 169)).toBe(71);
    // the four cells cover every 2010 customer once
    expect(evidence.ai_layer.cells.reduce((s, c) => s + c.n, 0)).toBe(2058);
  });

  test("the two example cards: 64% and 54% chance", () => {
    expect(evidence.ai_layer.examples.slice(0, 2).map((e) => whole(e.forest_p))).toEqual([64, 54]);
  });

  test("customers scored per type in 2010, in the site's copy and in the report (keyed from 0 there)", () => {
    const names = ["Young manual workers", "Service workers", "Technicians", "Married graduates", "Young singles", "Retirees", "Previous responders"];
    const ids = names.map((name) => types.types[typeIndex(name)]?.type_id ?? 0);
    const site = ids.map((id) => evidence.e8.types_scored.find((t) => t.type_id === id)?.n);
    const source = ids.map((id) => num(result, "types_scored", String(id - 1), "n"));
    expect(site).toEqual([54, 144, 117, 216, 192, 203, 711]);
    expect(source).toEqual([54, 144, 117, 216, 192, 203, 711]);
  });
});

describe("chapter 7: the sources table, each row read from the file it names", () => {
  /** A row's display text, and the value at its pointer in the file it names, rounded as the row shows it. */
  const fact = (label: string): [string, number] => {
    const row = modelCard.facts.find((f) => f.label === label);
    if (!row) throw new Error(`No fact labelled ${label}`);
    const at = num(report(row.file), ...row.pointer.split("/").slice(1));
    const shown = row.display.endsWith("%") ? whole(at) : row.display.includes(",") ? at : Number(at.toFixed(row.display.split(".")[1]?.length ?? 0));
    return [row.display, shown];
  };

  test("each row's value, read from the file it names", () => {
    expect(fact("Rows in the bank's file")).toEqual(["41,188", 41188]);
    expect(fact("Customers held back for testing (2008–09, 20%)")).toEqual(["7,824", 7824]);
    expect(fact("Customers of 2010, locked until the final test")).toEqual(["2,058", 2058]);
    expect(fact("Average share of a customer's strongest type")).toEqual(["82%", 82]);
    expect(fact("Random forest: ranking quality out of fold (AUC, 5 folds)")).toEqual(["0.73", 0.73]);
    expect(fact("Check 1: largest bias of any cell (logit scale)")).toEqual(["0.058", 0.058]);
    expect(fact("Model-error noise added to every cell (logit scale)")).toEqual(["0.035", 0.035]);
    expect(fact("AI persona answers recorded for 2008–09 customers (three moments each)")).toEqual(["6,174", 6174]);
    expect(fact("Passed the automated checks (format, gate order, English, figures in the facts)")).toEqual(["5,719", 5719]);
    expect(fact("Shown in chapter 3 (four customers per type, three moments)")).toEqual(["120", 120]);
  });

  test("the held-back and locked counts add up with the model-building rows to the file less its duplicates", () => {
    const dq = report("reports/data_quality.json");
    const rows = ["dev", "test", "locked"].map((k) => num(dq, "split", "rows", k));
    expect(rows.slice(1)).toEqual([7824, 2058]);
    expect(rows.reduce((a, b) => a + b, 0)).toBe(41188 - num(dq, "duplicates", "exact_dropped"));
  });

  test("the persona counts, recounted: 6,174 answers less those left out is 5,719; 120 shown is 10 types × 4 × 3", () => {
    const left = Object.values(persona.checks.left_out).reduce((s, x) => s + x, 0);
    expect(6174 - left).toBe(5719);
    expect(persona.checks.answers - left).toBe(persona.checks.passed);
    const shown = persona.types.reduce((s, t) => s + t.customers.length, 0) * 3;
    expect(shown).toBe(120);
  });

  test("test E6: n=23 for married to single and married to divorced; up to 15.6 points; the 95% range rule", () => {
    const e6 = report("reports/e6/result.json");
    const n = (id: string) => evidence.e6.comparisons.find((c) => c.id === id)?.customers;
    expect([n("marital: married to single"), n("marital: married to divorced")]).toEqual([23, 23]);
    expect(evidence.e6.comparisons.find((c) => c.id === "age: to 60")?.range[1]).toBe(15.6);
    expect(num(e6, "comparisons", "age: to 60", "range_points", 1)).toBe(15.6);
    const copy = readFileSync("src/chapters/Built.tsx", "utf8") + readFileSync("src/content/story.json", "utf8");
    expect(copy).toContain("its 95% range excludes 0");
  });

  test("the theme hand check: 34 of 40, recounted from its rows", () => {
    const rows = csvRows("reports/e6/theme_check.csv");
    expect(rows.length).toBe(40);
    expect(rows.filter((r) => r.judge_agrees === "yes").length).toBe(34);
    expect([evidence.e6.theme_check.agreed, evidence.e6.theme_check.of]).toEqual([34, 40]);
  });
});

describe("chapter 3: the default type's persona cards and the refusals", () => {
  test("ages 37 and 59; estimates 62% and 68%", () => {
    const cards = persona.types.flatMap((t) => t.customers as { customer_id: number; age: number; estimate: number }[]);
    const byId = (id: number) => cards.find((c) => c.customer_id === id);
    expect([byId(30307)?.age, byId(37367)?.age]).toEqual([37, 59]);
    expect([whole(byId(38912)?.estimate ?? 0), whole(byId(37367)?.estimate ?? 0)]).toEqual([62, 68]);
  });

  test("91 refusals of the example call; 88 for Previous responders", () => {
    expect(persona.calls.refusals.example.total).toBe(91);
    const id = types.types[typeIndex("Previous responders")]?.type_id;
    expect(persona.types.find((t) => t.type_id === id)?.refusals.total).toBe(88);
  });
});

describe("chapters 4 and 5: the engine's default run (seed in engine.json, example offer, Previous responders)", () => {
  const run = runEngine(doc, doc.constants.seed);
  const t = typeIndex("Previous responders");
  const { o, tau } = offerIndex(doc.levels, doc.example_offer);
  const c = (ch: string) => (doc.levels.channel as readonly string[]).indexOf(ch);

  test("chapter 4: app push 5.9%, SMS 5.5%, email 5.5%, phone call 4.3%, summed here from R, S and B", () => {
    const d = run.dims;
    const O = d.tau * d.k * d.l * d.r;
    const yes = (ch: string) => {
      let sum = 0;
      for (let s = 0; s < d.n; s++) {
        const sc = (s * d.T + t) * d.C + c(ch);
        const r = run.R[sc * d.tau + tau] ?? 0;
        sum += r * (run.S[sc * O + o] ?? 0) + (1 - r) * (run.B[sc] ?? 0);
      }
      return oneDecimal((100 * sum) / d.n);
    };
    expect(["app", "sms", "email", "call"].map(yes)).toEqual([5.9, 5.5, 5.5, 4.3]);
  });

  test("chapter 5: app push within 1 point of the best in 142 of 200 futures, counted here", () => {
    const d = run.dims;
    const slice = fanSlice(run.A, d, t, o);
    const tol = doc.constants.delta + doc.constants.tie_eps;
    let within = 0;
    for (let s = 0; s < d.n; s++) {
      const row = Array.from({ length: d.C }, (_, k) => slice[s * d.C + k] ?? 0);
      if (Math.max(...row) - (row[c("app")] ?? 0) <= tol) within += 1;
    }
    expect([within, d.n]).toEqual([142, 200]);
  });

  test("chapter 5: break-even ratios are 1 / the mean rate of the 20 versions; 17 of 20 agree at 10×", () => {
    const rates = doc.decision_b.rates;
    const breakEven = (k: number) => oneDecimal(rates.length / rates.reduce((s, row) => s + (row[k] ?? 0), 0));
    const order = ["Older manual workers", "Young manual workers", "Service workers", "Technicians", "Missing-data group",
      "Married graduates", "Young single graduates", "Young singles", "Previous responders"].map(typeIndex);
    expect(order.map(breakEven)).toEqual([15.9, 14.5, 14.2, 13.8, 12.2, 13.5, 11.3, 9.2, 3.2]);
    const agreeing = (k: number) => {
      const pays = rates.filter((row) => (row[k] ?? 0) * 10 > 1).length;
      return Math.max(pays, rates.length - pays);
    };
    expect(agreeing(typeIndex("Young singles"))).toBe(17);
  });
});

/* Headline figures that other tests checked only as copy, or through a formatter given hand-typed inputs
 * (the review of the already-counted figures, 2026-12-19). Each is recomputed here from the data. */
describe("headline claims, recomputed from the data", () => {
  test("chapter 2: the type most likely to say yes does so 10 times as often as the least likely", () => {
    const rates = types.types.map((t) => t.yes_rate);
    expect(Math.round(Math.max(...rates) / Math.min(...rates))).toBe(10);
  });

  test("chapter 4: whatever offer, app push or SMS gets the most yeses for at least 8 of 10 types", () => {
    const run = runEngine(doc, doc.constants.seed);
    const d = run.dims;
    const O = d.tau * d.k * d.l * d.r;
    const { levels } = doc;
    const leadsPerOffer: number[] = [];
    for (const timing of levels.timing) for (const clarity of levels.clarity) for (const lock_in_months of levels.lock_in_months)
      for (const rate_pct of levels.rate_pct) {
        const { o, tau } = offerIndex(levels, { timing, clarity, lock_in_months, rate_pct });
        let leads = 0;
        for (let t = 0; t < d.T; t++) {
          const yes = levels.channel.map((_, c) => {
            let sum = 0;
            for (let s = 0; s < d.n; s++) {
              const sc = (s * d.T + t) * d.C + c;
              const r = run.R[sc * d.tau + tau] ?? 0;
              sum += r * (run.S[sc * O + o] ?? 0) + (1 - r) * (run.B[sc] ?? 0);
            }
            return sum;
          });
          const best = levels.channel[yes.indexOf(Math.max(...yes))];
          if (best === "app" || best === "sms") leads += 1;
        }
        leadsPerOffer.push(leads);
      }
    expect(leadsPerOffer.length).toBe(16);
    expect(Math.min(...leadsPerOffer)).toBeGreaterThanOrEqual(8);
  });

  test("chapter 5: Robust means 160 of 200 futures or more", () => {
    expect(doc.constants.robust * doc.constants.n_scenarios).toBe(160);
  });

  test("chapter 6: 52 in 100 said yes in 2010, against 9 in 100 before", () => {
    expect(whole(evidence.e8.observed)).toBe(52);
    expect(whole(num(report("reports/data_quality.json"), "dev_only", "base_rate"))).toBe(9);
  });

  test("chapter 6: level −6.9 points; 2 of 8 types off by more than 10 points, up to 12.1", () => {
    const [forest] = evidence.e8.systems;
    expect(points(forest?.gap ?? 0)).toBe(-6.9);
    const observed = new Map(evidence.e8.types_scored.map((t) => [t.type_id, t.observed]));
    const errors = (forest?.per_type ?? []).filter((p) => observed.has(p.type_id))
      .map((p) => Math.abs(p.predicted - (observed.get(p.type_id) ?? 0))).sort((a, b) => b - a);
    const big = errors.filter((e) => e > 0.1);
    expect([big.length, errors.length]).toEqual([2, 8]);
    expect(points(big[0] ?? 0)).toBe(12.1);
  });

  test("chapter 6: each verdict agrees with its bar (AUC 0.70, type order 0.8, middle error 10 points)", () => {
    for (const s of evidence.e8.systems) {
      expect(s.auc_passes).toBe(s.auc >= 0.7);
      expect(s.spearman_passes).toBe(s.spearman >= 0.8);
      expect(s.median_error_passes).toBe(s.median_error <= 0.1);
    }
  });
});
