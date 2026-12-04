/** B-067: any of the 16 offers on chapters 4 and 5 (M5b plan, section 2). */
import { renderHook, act } from "@testing-library/react";
import type { ReactNode } from "react";
import { MemoryRouter, useLocation } from "react-router";
import { describe, expect, test } from "vitest";
import engineJson from "../public/data/v1/engine.json";
import { fanData } from "../src/chapters/fan";
import { riverRows } from "../src/chapters/rivers";
import type { EngineDoc } from "../src/data/schema-types";
import { offerIndex } from "../src/engine/acceptance";
import {
  EXAMPLE_OFFER, offerParam, parseOfferParam, sameOffer, useOffer, withOffer, type Offer,
} from "../src/engine/offer";
import { runEngine } from "../src/engine/run";

const doc = engineJson as unknown as EngineDoc;
const run = runEngine(doc, 7, 40);

const ALL: Offer[] = (["after_payday", "before_payday"] as const).flatMap((timing) =>
  (["plain", "jargon"] as const).flatMap((clarity) =>
    ([3, 12] as const).flatMap((lock_in_months) =>
      ([2, 3] as const).map((rate_pct) => ({ timing, clarity, lock_in_months, rate_pct })))));

describe("the offer in the URL", () => {
  test("every offer round-trips through ?offer=", () => {
    expect(ALL).toHaveLength(16);
    for (const offer of ALL) expect(parseOfferParam(offerParam(offer))).toEqual(offer);
    expect(offerParam(EXAMPLE_OFFER)).toBe("after-plain-3-2");
    expect(offerParam({ timing: "before_payday", clarity: "jargon", lock_in_months: 12, rate_pct: 3 })).toBe("before-jargon-12-3");
  });

  test.each([null, "", "after-plain-3", "after-plain-6-2", "AFTER-plain-3-2", "after-plain-3-2 ", "x"])("%j is not an offer", (v) => {
    expect(parseOfferParam(v)).toBeNull();
  });

  test("the example offer writes no ?offer=; others keep the other parameters", () => {
    expect(withOffer("?type=3&offer=before-plain-3-2", EXAMPLE_OFFER)).toBe("?type=3");
    expect(withOffer("?type=3", { ...EXAMPLE_OFFER, rate_pct: 3 })).toBe("?type=3&offer=after-plain-3-3");
    expect(withOffer("", EXAMPLE_OFFER)).toBe("");
    expect(sameOffer(EXAMPLE_OFFER, { ...EXAMPLE_OFFER })).toBe(true);
    expect(sameOffer(EXAMPLE_OFFER, { ...EXAMPLE_OFFER, clarity: "jargon" })).toBe(false);
  });

  test("useOffer reads the URL, falls back to the example, and writes a new offer", () => {
    const where = { search: "" };
    const wrapper = ({ children }: { children: ReactNode }) => (
      <MemoryRouter initialEntries={["/try?type=2&offer=nonsense"]}>
        {children}
      </MemoryRouter>
    );
    const { result } = renderHook(() => {
      where.search = useLocation().search;
      return useOffer();
    }, { wrapper });
    expect(result.current[0]).toEqual(EXAMPLE_OFFER);
    act(() => result.current[1]({ ...EXAMPLE_OFFER, lock_in_months: 12 }));
    expect(result.current[0]).toEqual({ ...EXAMPLE_OFFER, lock_in_months: 12 });
    expect(where.search).toBe("?type=2&offer=after-plain-12-2");
  });
});

describe("the engine for any offer", () => {
  test("the 16 offers have 16 distinct indexes; the example's matches the document's", () => {
    const indexes = ALL.map((offer) => offerIndex(doc.levels, offer).o);
    expect(new Set(indexes).size).toBe(16);
    expect(offerIndex(doc.levels, EXAMPLE_OFFER)).toEqual(offerIndex(doc.levels, doc.example_offer));
  });

  test("every offer x channel cell has data for every type", () => {
    for (let t = 0; t < 10; t++) {
      for (const offer of ALL) {
        const rows = riverRows(run, doc, t, offer);
        expect(rows).toHaveLength(4);
        for (const row of rows) expect(Number.isFinite(row.yes) && row.yes > 0).toBe(true);
      }
    }
  });

  test("with no offer given, the fan and rivers use the example offer, as before", () => {
    expect(fanData(run, doc, 3)).toEqual(fanData(run, doc, 3, EXAMPLE_OFFER));
    expect(riverRows(run, doc, 3)).toEqual(riverRows(run, doc, 3, EXAMPLE_OFFER));
  });

  test("a different offer gives a different fan", () => {
    const jargon = fanData(run, doc, 3, { ...EXAMPLE_OFFER, clarity: "jargon" });
    expect(jargon.rows.map((r) => r.median)).not.toEqual(fanData(run, doc, 3).rows.map((r) => r.median));
  });
});
