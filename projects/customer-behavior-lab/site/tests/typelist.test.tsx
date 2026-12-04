import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";
import galaxyJson from "../public/data/v1/galaxy.json";
import metaJson from "../public/data/v1/meta.json";
import typesJson from "../public/data/v1/types.json";
import { inHundred, TypeList } from "../src/chapters/TypeList";
import { resetSiteData, siteData } from "../src/data/useSiteData";
import type { TypesDoc } from "../src/data/schema-types";

const types = (typesJson as TypesDoc).types;
const files: Record<string, unknown> = { galaxy: galaxyJson, types: typesJson, meta: metaJson };

function serveData(fail = false) {
  vi.stubGlobal("fetch", vi.fn(async (url: string) => {
    const name = url.replace("/data/v1/", "").replace(".json", "");
    if (fail) return { ok: false, status: 404, json: async () => ({}) };
    return { ok: true, status: 200, json: async () => files[name] };
  }));
}

beforeEach(() => resetSiteData());
afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

describe("inHundred", () => {
  test("rounds half up, like the 100 figures", () => {
    expect(inHundred(0.0543)).toBe(5);
    expect(inHundred(0.125)).toBe(13);
    expect(inHundred(0.5478)).toBe(55);
  });
});

describe("TypeList", () => {
  test("ten buttons with numeral, name and rate, pressed state from the choice", () => {
    render(<TypeList types={types} selected={6} onSelect={() => undefined} />);
    const list = screen.getByRole("list", { name: "The ten customer types" });
    const buttons = within(list).getAllByRole("button");
    expect(buttons).toHaveLength(10);
    expect(buttons[0]?.textContent).toBe("1Older manual workers5 in 100 said yes · 3,517 people");
    expect(buttons.map((b) => b.getAttribute("aria-pressed"))).toEqual(
      ["false", "false", "false", "false", "false", "true", "false", "false", "false", "false"]);
    expect(list.querySelector('.num[data-type="10"]')?.getAttribute("aria-hidden")).toBe("true");
  });
  test("clicking picks a type; clicking the chosen one clears it", () => {
    const onSelect = vi.fn();
    const { rerender } = render(<TypeList types={types} selected={null} onSelect={onSelect} />);
    fireEvent.click(screen.getByRole("button", { name: /Retirees/ }));
    expect(onSelect).toHaveBeenLastCalledWith(9);
    rerender(<TypeList types={types} selected={9} onSelect={onSelect} />);
    fireEvent.click(screen.getByRole("button", { name: /Retirees/ }));
    expect(onSelect).toHaveBeenLastCalledWith(null);
  });
});

describe("site data", () => {
  test("a failed fetch rejects with the file and status", async () => {
    serveData(true);
    await expect(siteData()).rejects.toThrow("/data/v1/galaxy.json: HTTP 404");
  });

  test("loads once and shares the promise", async () => {
    serveData();
    const a = siteData(), b = siteData();
    expect(a).toBe(b);
    expect((await a).galaxy.n).toBe(31294);
    expect(vi.mocked(fetch)).toHaveBeenCalledTimes(3);
  });
});
