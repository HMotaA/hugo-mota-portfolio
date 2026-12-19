/** Option A of the chapter headings (decided by Claude on Hugo's delegation, 2026-12-19): the chapter's name is the
 * question (CHAPTERS.title, in the bar, the eyebrow and the page title); its h1 states the chapter's answer as a claim.
 * The h1s of chapters 3 to 7 are the judge's copy in story.json; a figure in a headline is recomputed here from the data. */
import { expect, test } from "vitest";
import engineJson from "../public/data/v1/engine.json";
import built from "../src/chapters/Built.tsx?raw";
import { DISPLAY_CHANNELS, riverRows } from "../src/chapters/rivers";
import tryIt from "../src/chapters/Try.tsx?raw";
import why from "../src/chapters/Why.tsx?raw";
import story from "../src/content/story.json";
import type { EngineDoc } from "../src/data/schema-types";
import type { Offer } from "../src/engine/offer";
import { runEngine } from "../src/engine/run";

const doc = engineJson as unknown as EngineDoc;

test("the headlines word for word", () => {
  expect(story.persona.h1).toBe("AI personas suggest why a likely customer might still say no");
  expect(story.headlines["4"]).toBe("App push or SMS reaches at least 8 of 10 types");
  expect(story.headlines["5"]).toBe("200 futures show whether one channel leads");
  expect(story.trust.h1).toBe("It held its overall level, not its ranking");
  expect(story.headlines["7"]).toBe("Real data says who; a simulation, how; AI, why");
});

test("chapter 4's lede says the h1 covers all 10 types and the bars show one (a cold reader couldn't find 8 of 10 on the page, 2026-12-19)", () => {
  expect(story.headlineScope["4"]).toBe(
    "Whatever offer you build below, app push or SMS gets the most yeses for at least 8 of the 10 types. The bars show one type at a time.",
  );
  expect(why).toContain('{story.headlineScope["4"]} <b>{name}</b>');
});

test("chapters 4, 5 and 7 read their h1 from story.json, not from the component", () => {
  expect(why).toContain('{story.headlines["4"]}');
  expect(tryIt).toContain('{story.headlines["5"]}');
  expect(built).toContain('{story.headlines["7"]}');
});

test("chapter 4's figure: over all 16 offers, app or SMS leads for at least 8 of the 10 types, and exactly 8 at worst", () => {
  const run = runEngine(doc, doc.constants.seed);
  const counts: number[] = [];
  for (const timing of ["after_payday", "before_payday"] as const)
    for (const clarity of ["plain", "jargon"] as const)
      for (const lock_in_months of [3, 12] as const)
        for (const rate_pct of [2, 3] as const) {
          const offer: Offer = { timing, clarity, lock_in_months, rate_pct };
          let n = 0;
          for (let t = 0; t < 10; t++) {
            const rows = riverRows(run, doc, t, offer);
            const lead = rows.reduce((a, b) => (b.yes > a.yes ? b : a));
            if (lead.channel === "app" || lead.channel === "sms") n++;
          }
          counts.push(n);
        }
  expect(counts).toHaveLength(16);
  expect(Math.min(...counts)).toBe(8);
  expect(run.dims.T).toBe(10);
  expect(DISPLAY_CHANNELS).toEqual(["app", "sms", "email", "call"]);
});

test("chapter 5's figure: 200 futures", () => {
  expect(doc.constants.n_scenarios).toBe(200);
});
