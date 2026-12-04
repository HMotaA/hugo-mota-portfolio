/** B-068: the offer builder (chapters 4-5) and whom to contact (decision B, chapter 5) (M5b plan, sections 2-3). */
import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { MemoryRouter, useLocation } from "react-router";
import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";
import engineJson from "../public/data/v1/engine.json";
import typesJson from "../public/data/v1/types.json";
import fixture from "../fixtures/decision_b.json";
import { describeOffer, hasRecordedCall, OfferSwitches } from "../src/chapters/OfferSwitches";
import Try from "../src/chapters/Try";
import Why from "../src/chapters/Why";
import story from "../src/content/story.json";
import { resetEngineData } from "../src/data/engineData";
import type { EngineDoc } from "../src/data/schema-types";
import { resetTypesData } from "../src/data/typesData";
import { decide, positionOf, ratioAt } from "../src/engine/decisionB";
import { EXAMPLE_OFFER } from "../src/engine/offer";

const doc = engineJson as unknown as EngineDoc;

beforeEach(() => {
  resetEngineData();
  resetTypesData();
  vi.stubGlobal("fetch", vi.fn(async (url: string) => ({
    ok: true, status: 200, json: async () => (url.includes("engine") ? engineJson : typesJson),
  })));
  vi.stubGlobal("matchMedia", () => ({ matches: true }));
  vi.spyOn(HTMLCanvasElement.prototype, "getContext").mockReturnValue(null);
});

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
});

function page(Page: () => React.JSX.Element, entry: string) {
  const where = { search: "" };
  const Probe = () => {
    where.search = useLocation().search;
    return null;
  };
  render(
    <MemoryRouter initialEntries={[entry]}>
      <Page />
      <Probe />
    </MemoryRouter>,
  );
  return where;
}

describe("decision B in the browser", () => {
  test("matches the Python decide on every fixture ratio (the rates engine.json ships)", () => {
    const block = doc.decision_b;
    expect([block.robust, block.leaning]).toEqual([0.8, 0.6]);
    for (const [ratio, expected] of Object.entries(fixture.cases)) {
      const got = decide(block.rates, Number(ratio), block.robust, block.leaning);
      expect(got.map((d) => ({ type_id: d.type_id, contact: d.contact, agree: Number(d.agree.toFixed(6)), label: d.label })))
        .toEqual(expected);
    }
    const breakEven = decide(block.rates, 20, 0.8, 0.6).map((d) => Number(d.breakEven.toFixed(4)));
    expect(breakEven).toEqual(fixture.break_even);
  });

  test("\"Depends on assumptions\" can happen (the old rule never produced it)", () => {
    const labels = decide(doc.decision_b.rates, 14, 0.8, 0.6).map((d) => d.label);
    expect(labels).toContain("Depends on assumptions");
  });

  test("the slider's log scale from 1 to 100", () => {
    expect([ratioAt(0), ratioAt(500), ratioAt(1000), ratioAt(-5), ratioAt(2000)]).toEqual([1, 10, 100, 1, 100]);
    expect(ratioAt(positionOf(20))).toBe(20);
    expect(positionOf(1)).toBe(0);
  });
});

describe("the offer switches", () => {
  test("four levers, the chosen one marked, the example flagged, the assumptions line", () => {
    const onChange = vi.fn();
    render(<OfferSwitches offer={EXAMPLE_OFFER} onChange={onChange} />);
    const groups = screen.getAllByRole("radiogroup");
    expect(groups.map((g) => g.getAttribute("aria-label"))).toEqual(["When it's sent", "Wording", "Money locked for", "Rate"]);
    expect(screen.getByText(story.builder.example)).toBeTruthy();
    expect(screen.getByText(story.builder.assumptions)).toBeTruthy();
    expect((screen.getByRole("radio", { name: "Plain words" }) as HTMLInputElement).checked).toBe(true);
    fireEvent.click(screen.getByRole("radio", { name: "12 months" }));
    expect(onChange).toHaveBeenCalledWith({ ...EXAMPLE_OFFER, lock_in_months: 12 });
  });

  test("the offer in words, and which calls have recorded AI answers", () => {
    expect(describeOffer(EXAMPLE_OFFER)).toBe("a plain 3-month offer at 2%, sent after payday");
    expect(describeOffer({ timing: "before_payday", clarity: "jargon", lock_in_months: 12, rate_pct: 3 }))
      .toBe("a jargon 12-month offer at 3%, sent before payday");
    expect(hasRecordedCall(EXAMPLE_OFFER)).toBe(true);
    expect(hasRecordedCall({ ...EXAMPLE_OFFER, clarity: "jargon" })).toBe(true);
    expect(hasRecordedCall({ ...EXAMPLE_OFFER, rate_pct: 3 })).toBe(true);
    expect(hasRecordedCall({ ...EXAMPLE_OFFER, clarity: "jargon", rate_pct: 3 })).toBe(false);
    expect(hasRecordedCall({ ...EXAMPLE_OFFER, timing: "before_payday" })).toBe(false);
  });
});

describe("chapter 5 with the builder", () => {
  test("a switch writes ?offer= and the lede follows; the recorded-call line follows the offer", async () => {
    const where = page(Try, "/try?type=3&seed=42");
    await screen.findByRole("img");
    expect(screen.getByText(story.builder.recorded)).toBeTruthy();
    fireEvent.click(screen.getByRole("radio", { name: "Before payday" }));
    expect(where.search).toBe("?type=3&seed=42&offer=before-plain-3-2");
    expect(screen.getByText(/One offer \(a plain 3-month offer at 2%, sent before payday\)/)).toBeTruthy();
    expect(screen.getByText(story.builder.not_recorded)).toBeTruthy();
  });

  test("whom to contact: ten types, the slider, the caveat beside it", async () => {
    page(Try, "/try?type=3&seed=42");
    const panel = (await screen.findByRole("heading", { name: /Whom to contact/ })).closest("section") as HTMLElement;
    expect(within(panel).getByText("● Real model, standardized")).toBeTruthy();
    expect(panel.querySelectorAll(".decisions li")).toHaveLength(10);
    expect(within(panel).getByText("A yes is worth 10 times the cost of a contact")).toBeTruthy();
    // at the default the decision splits: the types whose break-even is above 10 are not worth contacting
    const verdicts = Array.from(panel.querySelectorAll(".decisions b")).map((b) => b.textContent);
    expect(verdicts.filter((v) => v === "Contact")).toHaveLength(3);
    expect(verdicts.filter((v) => v === "Don't contact")).toHaveLength(7);
    expect(within(panel).getByText(story.contact.caveat)).toBeTruthy();
    fireEvent.change(within(panel).getByRole("slider"), { target: { value: "0" } });
    expect(within(panel).getByText("A yes is worth 1 times the cost of a contact")).toBeTruthy();
    expect(Array.from(panel.querySelectorAll(".decisions b")).every((b) => b.textContent === "Don't contact")).toBe(true);
  });
});

describe("chapter 4 follows the offer", () => {
  test("the rivers and the lede use ?offer=", async () => {
    page(Why, "/why?type=3&offer=after-jargon-12-3");
    await waitFor(() => expect(document.querySelectorAll(".river").length).toBeGreaterThan(0));
    expect(document.querySelector(".lede")?.textContent).toContain("with a jargon 12-month offer at 3%, sent after payday,");
    expect((screen.getByRole("radio", { name: "Bank jargon" }) as HTMLInputElement).checked).toBe(true);
  });
});
