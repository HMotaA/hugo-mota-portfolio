/** B-058: chapter 3's data loader and its pure helpers (M5 plan, sections 3-4). */
import { renderHook, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";
import personaJson from "../public/data/v1/persona.json";
import {
  bankLine, customersOf, footerLine, leftOutLabel, longDate, percent, personaLabel, sourceLabel, stoppedLabel, whoLine,
  WORDS, type PersonaCustomer,
} from "../src/chapters/personaView";
import story from "../src/content/story.json";
import { loadPersona, personaData, resetPersonaData, usePersonaData } from "../src/data/personaData";
import type { PersonaDoc } from "../src/data/schema-types";

const doc = personaJson as unknown as PersonaDoc;
const first = doc.types[0]?.customers[0] as PersonaCustomer;

beforeEach(() => resetPersonaData());
afterEach(() => vi.unstubAllGlobals());

describe("loadPersona", () => {
  test("fetches persona.json from the base and returns it", async () => {
    const fetchJson = vi.fn(async () => doc);
    expect(await loadPersona("/base", fetchJson)).toBe(doc);
    expect(fetchJson).toHaveBeenCalledWith("/base/persona.json");
  });

  test("refuses another contract", async () => {
    await expect(loadPersona("/d", async () => ({ ...doc, contract: "site-data/v2" }))).rejects.toThrow(/contract/);
  });

  test("refuses a type without four customers, or a customer without three answers", async () => {
    const short = structuredClone(doc);
    short.types[2]?.customers.pop();
    await expect(loadPersona("/d", async () => short)).rejects.toThrow("type 3 has 3 customers, expected 4");
    const thin = structuredClone(doc);
    thin.types[0]?.customers[1]?.answers.pop();
    await expect(loadPersona("/d", async () => thin)).rejects.toThrow(/customer \d+ has 2 answers, expected 3/);
  });

  test("personaData loads once per visit; reset forgets it", async () => {
    const fetchMock = vi.fn(async () => ({ ok: true, status: 200, json: async () => doc }));
    vi.stubGlobal("fetch", fetchMock);
    const a = personaData();
    expect(personaData()).toBe(a);
    await a;
    resetPersonaData();
    await personaData();
    expect(fetchMock).toHaveBeenCalledTimes(2);
  });

  test("usePersonaData gives the data, or the error", async () => {
    vi.stubGlobal("fetch", vi.fn(async () => ({ ok: true, status: 200, json: async () => doc })));
    const ok = renderHook(() => usePersonaData());
    expect(ok.result.current).toEqual({ data: null, error: null });
    await waitFor(() => expect(ok.result.current.data).toBe(doc));
    resetPersonaData();
    vi.stubGlobal("fetch", vi.fn(async () => ({ ok: false, status: 500, json: async () => null })));
    const bad = renderHook(() => usePersonaData());
    await waitFor(() => expect(bad.result.current.error).toMatch(/persona/));
  });
});

describe("the helpers", () => {
  test("customersOf gives a type's four customers in order, or none", () => {
    expect(customersOf(doc, 9).map((c) => c.customer_id)).toEqual([8951, 20354, 37425, 38007]);
    expect(customersOf(doc, 11)).toEqual([]);
  });

  test.each([[0.0335, "3%"], [0.6758, "68%"], [0.004, "under 1%"], [0.005, "1%"], [0.19, "19%"]])("percent(%f)", (p, text) => {
    expect(percent(p)).toBe(text);
  });

  test("whoLine and bankLine put the bank's facts in words", () => {
    expect(whoLine(first)).toBe("56, blue-collar, married, 6 years of school");
    expect(bankLine({ ...first, housing_loan: true, personal_loan: null, earlier_campaigns: "said yes last time" }))
      .toBe("Housing loan: yes · Personal loan: unknown · Earlier campaigns: said yes last time");
    expect(bankLine({ ...first, housing_loan: false, personal_loan: false }))
      .toMatch(/^Housing loan: no · Personal loan: no · /);
  });

  test("the labels come from the judge's words", () => {
    expect(WORDS).toBe(story.persona);
    expect(personaLabel(1779)).toBe("AI persona of customer #1779, not their words");
    expect(stoppedLabel("considering")).toBe("Would consider it");
    expect(stoppedLabel("deal-breaker")).toBe("Said no: a deal-breaker");
    expect(leftOutLabel("language")).toBe("Left out: not in English");
    expect(leftOutLabel("hand check")).toBe("Left out: a fact the card doesn't give");
    expect(sourceLabel("real")).toBe("● Real");
    expect(sourceLabel("research")).toBe("Research");
  });

  test("longDate and the footer", () => {
    expect(longDate("2026-12-02")).toBe("2 December 2026");
    expect(longDate("2009-01-31")).toBe("31 January 2009");
    const line = footerLine(doc.recording);
    expect(line).toMatch(/^Recorded 2 December 2026 with Qwen3\.6-27B, before the 2010 data was opened\./);
    expect(line).not.toContain("R1");
    expect(line).toContain(doc.recording.rule);
    expect(line).toMatch(/How the answers were checked: chapter 7\.$/);
  });
});
