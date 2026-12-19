/** M7 A2 (design review finding 7): chapter 7's sources table stacks per row under 640 px. Each cell carries its column
 * name for the stacked view; the CSS hides the header row and labels each cell only inside the phone media query. The
 * end-to-end check of the rendered phone layout is e2e/built-table.spec.ts. */
import { cleanup, render } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { afterEach, expect, test } from "vitest";
import Built from "../src/chapters/Built";
import css from "../src/styles.css?raw";

afterEach(cleanup);

test("every value, layer and source cell carries its column name", () => {
  render(
    <MemoryRouter initialEntries={["/built"]}>
      <Built />
    </MemoryRouter>,
  );
  const rows = [...document.querySelectorAll("table.facts tbody tr")];
  expect(rows.length).toBeGreaterThan(10);
  rows.forEach((r) => expect([...r.querySelectorAll("td")].map((d) => d.getAttribute("data-label"))).toEqual(["Value", "Layer", "Source"]));
});

test("under 640 px the header row hides, rows stack and each cell shows its column name; wider, nothing changes", () => {
  const text = css.replace(/\/\*[\s\S]*?\*\//g, "");
  const block = /@media \(max-width: 640px\) \{((?:[^{}]*\{[^{}]*\})*)[^{}]*\}/g;
  const phone = [...text.matchAll(block)].map((m) => m[1] ?? "").join("\n");
  expect(phone).toMatch(/\.facts thead \{ display: none \}/);
  expect(phone).toMatch(/\.facts tr \{ display: grid;/);
  expect(phone).toMatch(/\.facts td::before \{ content: attr\(data-label\) ": "/);
  expect(phone).toMatch(/\.facts code \{ overflow-wrap: anywhere \}/);
  const outside = text.replace(block, "");
  expect(outside).not.toMatch(/\.facts thead \{ display: none \}/);
});
