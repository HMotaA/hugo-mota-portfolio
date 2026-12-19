import { cleanup, render, screen, within } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { afterEach, describe, expect, test } from "vitest";
import Built from "../src/chapters/Built";
import card from "../src/content/model-card.json";

afterEach(cleanup);

const page = () =>
  render(
    <MemoryRouter initialEntries={["/built"]}>
      <Built />
    </MemoryRouter>,
  );

describe("chapter 7, the model card", () => {
  test("eyebrow question, heading and the card's lede", () => {
    page();
    expect(screen.getByRole("heading", { level: 1, name: "Real data says who; a simulation, how; AI, why" })).toBeTruthy();
    expect(screen.getByText("What's real, what's synthetic?")).toBeTruthy();
    expect(screen.getByText(card.lede)).toBeTruthy();
  });

  test("three layers in order, each with its mark, what it is and what it is used for", () => {
    page();
    const layers = Array.from(document.querySelectorAll(".layers > li"));
    expect(layers.map((li) => li.getAttribute("data-source"))).toEqual(["real", "synthetic", "ai-inferred"]);
    expect(layers.map((li) => li.querySelector("h2")?.textContent)).toEqual(["● Real", "◇ Synthetic", "✦ AI"]);
    layers.forEach((li, i) => {
      expect(li.textContent).toContain(card.layers[i]?.what);
      expect(li.textContent).toContain(card.layers[i]?.used_for);
    });
  });

  test("every number with its layer and source file, in the card's order", () => {
    page();
    const table = screen.getByRole("table", { name: "Every number on this page, with its source file" });
    expect(within(table).getAllByRole("columnheader").map((h) => h.textContent)).toEqual(["What", "Value", "Layer", "Source"]);
    const rows = within(table).getAllByRole("row").slice(1).map((r) => Array.from(r.children).map((c) => c.textContent));
    const mark = { real: "● Real", synthetic: "◇ Synthetic", "ai-inferred": "✦ AI" } as Record<string, string>;
    expect(rows).toEqual(card.facts.map((f) => [f.label, f.display, mark[f.layer], f.file]));
    expect(rows).toHaveLength(22);
  });

  test("the table's scroll box is a labelled region a keyboard can reach", () => {
    page();
    const region = screen.getByRole("region", { name: "The numbers and their sources" });
    expect(region.getAttribute("tabindex")).toBe("0");
    expect(within(region).getByRole("table")).toBeTruthy();
  });

  test("the protocol in order and the limits", () => {
    page();
    expect(Array.from(document.querySelectorAll(".steps > li")).map((li) => li.textContent)).toEqual(card.protocol);
    expect(Array.from(document.querySelectorAll(".limits > li")).map((li) => li.textContent)).toEqual(card.limits);
    expect(screen.getByRole("heading", { level: 2, name: "How it was done" })).toBeTruthy();
    expect(screen.getByRole("heading", { level: 2, name: "Limits" })).toBeTruthy();
  });

  test("the role line, word for word as the owner approved it (2026-12-19), is the last step of how it was done", () => {
    const role =
      "Hugo Mota framed the problem, signed off the rules for the 2010 test before that year's data was opened, and made each product decision. Claude wrote the plans, tests and checks and judged every run; a local model (Qwen) wrote the code.";
    expect(card.protocol.at(-1)).toBe(role);
    expect(card.protocol.filter((step) => step.includes("Qwen"))).toEqual([role]);
    page();
    expect(Array.from(document.querySelectorAll(".steps > li")).at(-1)?.textContent).toBe(role);
  });

  test("the 2010 result is left to chapter 6, with a link to it", () => {
    page();
    const link = screen.getByRole("link", { name: "Chapter 6: Did the algorithm hold up a year later?" });
    expect(link.getAttribute("href")).toBe("/trust");
    expect(link.closest("p")?.textContent).toBe(`${card.next} Chapter 6: Did the algorithm hold up a year later?`);
    const text = document.body.textContent ?? "";
    for (const result of ["52.1", "45.3", "0.689", "0.517"]) expect(text).not.toContain(result);
  });
});
