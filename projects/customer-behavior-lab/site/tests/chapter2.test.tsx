import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { MemoryRouter, useLocation } from "react-router";
import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";
import galaxyJson from "../public/data/v1/galaxy.json";
import metaJson from "../public/data/v1/meta.json";
import typesJson from "../public/data/v1/types.json";
import { TenKinds } from "../src/chapters/TenKinds";
import type { TypesDoc } from "../src/data/schema-types";
import { resetSiteData } from "../src/data/useSiteData";

const types = (typesJson as TypesDoc).types;
/** The type at index i (fails loudly instead of a non-null assertion). */
function typeAt(i: number) {
  const t = types[i];
  if (!t) throw new Error(`no type at ${i}`);
  return t;
}
const files: Record<string, unknown> = { galaxy: galaxyJson, types: typesJson, meta: metaJson };

beforeEach(() => {
  resetSiteData();
  vi.stubGlobal("fetch", vi.fn(async (url: string) => ({
    ok: true, status: 200, json: async () => files[url.replace("/data/v1/", "").replace(".json", "")],
  })));
});
afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

describe("chapter 2 page", () => {
  function page(entry = "/types") {
    let search = "";
    const Probe = () => {
      search = useLocation().search;
      return null;
    };
    render(
      <MemoryRouter initialEntries={[entry]}>
        <TenKinds />
        <Probe />
      </MemoryRouter>,
    );
    return () => search;
  }

  test("ten cards of 100 real figures; filled count matches the printed rate", async () => {
    page();
    await waitFor(() => expect(screen.getAllByRole("button", { pressed: false })).toHaveLength(10));
    expect(screen.getByRole("heading", { level: 1, name: "Some types say yes 10 times as often as others." })).toBeTruthy();
    const cards = document.querySelectorAll(".tcard");
    expect(cards).toHaveLength(10);
    cards.forEach((card, i) => {
      const t = typeAt(i);
      expect(card.getAttribute("data-type")).toBe(String(t.type_id));
      expect(card.querySelectorAll(".fig")).toHaveLength(100);
      const filled = card.querySelectorAll(".fig.yes").length;
      expect(filled).toBe(Math.floor(100 * t.yes_rate + 0.5));
      expect(card.textContent).toContain(`${filled} in 100 said yes`);
    });
  });

  test("picking a card writes ?type and marks it pressed; picking again clears", async () => {
    const search = page("/types?type=3");
    await waitFor(() => expect(screen.getByRole("button", { pressed: true })).toBeTruthy());
    expect(screen.getByRole("button", { pressed: true }).textContent).toContain("Service workers");
    fireEvent.click(screen.getByRole("button", { name: /Retirees/ }));
    expect(search()).toBe("?type=9");
    expect(screen.getByRole("button", { pressed: true }).textContent).toContain("Retirees");
    fireEvent.click(screen.getByRole("button", { name: /Retirees/ }));
    expect(search()).toBe("");
    expect(screen.queryByRole("button", { pressed: true })).toBeNull();
  });

  test("a table with the same numbers: 10 rows", async () => {
    page();
    await waitFor(() => expect(screen.getByRole("table")).toBeTruthy());
    const table = screen.getByRole("table", { name: "The ten customer types, real customers of 2008–09" });
    const rows = within(table).getAllByRole("row");
    expect(rows).toHaveLength(11);
    expect(rows[10]?.textContent).toBe("10 · Previous responders61755");
    expect(screen.getByText("Show as a table")).toBeTruthy();
  });

  test("the figures are hidden from screen readers; the sampling rule is shown", async () => {
    page();
    await waitFor(() => expect(document.querySelectorAll(".figs")).toHaveLength(10));
    document.querySelectorAll(".figs").forEach((f) => expect(f.getAttribute("aria-hidden")).toBe("true"));
    // M7 A2 copy sweep: the seed and the rounding sit with the table, behind "Show as a table"
    expect(screen.getByText((typesJson as TypesDoc).sampling.rule).closest("details.astable")).not.toBeNull();
  });

  test("a failed load says so", async () => {
    vi.stubGlobal("fetch", vi.fn(async () => ({ ok: false, status: 500, json: async () => ({}) })));
    resetSiteData();
    page();
    await waitFor(() => expect(screen.getByText(/The data could not load/)).toBeTruthy());
  });
});
