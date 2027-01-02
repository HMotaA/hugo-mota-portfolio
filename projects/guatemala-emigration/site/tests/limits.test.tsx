// Tests for site/src/limits/Limits.tsx (M8, B-107): the limits, and method links that point to real files.
import { existsSync, readFileSync } from "node:fs";
import { resolve } from "node:path";
import { cleanup, render, screen, within } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";
import { LIMITS, Limits, METHOD, PROJECT, ROLE } from "../src/limits/Limits";

afterEach(() => cleanup());

describe("Limits", () => {
  it("says of the rules only what the audit page says", () => {
    const audit = readFileSync(resolve(process.cwd(), "../docs/checks/rules-audit/README.md"), "utf8");
    expect(audit).toContain("(2026-12-26,");
    expect(audit).toContain("Every rule's first commit is an ancestor of the first commit of its result.");
    expect(audit).toContain("The commit order can't show runs made and not committed.");
  });

  it("is the section headed Limits and method, with two sub-headings in order", () => {
    const { container } = render(<Limits />);
    const section = screen.getByRole("region", { name: "Limits and method" });
    expect(section.id).toBe("limits");
    expect(section.className).toBe("limits");
    expect([...container.querySelectorAll("h3")].map((h) => h.textContent)).toEqual([
      "What the study cannot say",
      "How it was built",
    ]);
  });

  it("lists the six limits word for word", () => {
    const { container } = render(<Limits />);
    expect([...container.querySelectorAll(".limits-list li")].map((l) => l.textContent)).toEqual([
      "It describes municipal patterns, not facts about any person or household.",
      "It shows associations, not causes: no design here isolates what made people leave.",
      "It counts households that still had someone at home in 2018. Households that left whole are not counted, so every share of households with someone who left is probably too low. Set against one US survey, the dated records miss 37% to 57% of the matching arrivals of 2010–2018, or 17% to 44% if emigrants with no declared year or not listed are counted. These are ranges over assumptions.",
      "Small places are hidden: a municipal figure needs at least 1,000 households and 10 with someone who left.",
      "The models were fitted on 18 departments; 4 more were kept apart to test them, but those were opened once for the prediction and once for the yearly rates, so they are not a clean test of anything shown here.",
      "Reading errors in the scanned 2002 report were simulated 200 times and none changed a model input, which the method made likely: it could draw only misreads that keep a column's total; the simulation does not cover the department totals, the earlier-emigration table or readings not on record.",
    ]);
    expect(LIMITS).toHaveLength(6);
    expect(container.querySelector(".limits-lead")?.textContent?.replace(/\s+/g, " ")).toBe(
      "The study's own audit of 26 December 2026 found each rule it checked committed before its results, and lists the exceptions. The order of commits (saved versions) cannot show a run that was made and never saved. For 11 later checks (26 to 29 December) and those since then, the public history cannot show which came first, the rule or the result. Later changes are dated amendments, and results computed afterwards are labelled as such.",
    );
  });

  it("says which audit checks stay failed and what no log proves", () => {
    const { container } = render(<Limits />);
    expect(container.querySelector(".limits-lead + .limits-fails")?.textContent?.replace(/\s+/g, " ")).toBe(
      "Six audit checks stay failed, five because a log is missing or proves nothing. So no log proves that the 4 test departments were opened only once for the yearly rates, or the assistant's closed questions only once.",
    );
    expect(METHOD.map((m) => m.path)).toContain("docs/checks/open_fails.json");
  });

  it("says which AI did what, as the document on the coder says it", () => {
    const { container } = render(<Limits />);
    expect(container.querySelector(".limits-role")?.textContent).toBe(ROLE);
    const doc = readFileSync(resolve(process.cwd(), "../docs/how-the-coder-was-judged.md"), "utf8").replace(/\s+/g, " ");
    // Key words only, on both sides.
    for (const text of [doc, ROLE]) for (const w of ["Qwen", "wrote most of the study's main code", "until 26 December 2026", "Claude Code", "the plans", "the tests", "judged every Qwen result", "has written all new code since, including most of the check scripts"]) expect(text).toContain(w);
  });

  it("links each method document on the base branch, and every linked file exists in the repo", () => {
    render(<Limits />);
    expect(PROJECT).toBe(
      "https://github.com/HMotaA/hugo-mota-portfolio/blob/main/projects/guatemala-emigration",
    );
    const links = within(screen.getByRole("region", { name: "Limits and method" })).getAllByRole("link");
    expect(links.map((a) => a.getAttribute("href"))).toEqual(METHOD.map((m) => `${PROJECT}/${m.path}`));
    expect(links.map((a) => a.textContent)).toEqual(METHOD.map((m) => m.text));
    expect(METHOD).toHaveLength(13);
    for (const m of METHOD) expect(existsSync(resolve(process.cwd(), "..", m.path)), m.path).toBe(true);
    expect(METHOD[0]?.path).toBe("docs/checks/rules-audit/README.md");
    expect(METHOD.map((m) => m.path)).toContain("src/suppress.py");
    expect(METHOD.map((m) => m.path)).toContain("docs/how-the-coder-was-judged.md");
  });
});
