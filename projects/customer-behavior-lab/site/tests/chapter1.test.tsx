import { readFileSync } from "node:fs";
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter, useLocation } from "react-router";
import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";
import galaxyJson from "../public/data/v1/galaxy.json";
import metaJson from "../public/data/v1/meta.json";
import typesJson from "../public/data/v1/types.json";
import { MeetThem, readout } from "../src/chapters/MeetThem";
import evidenceJson from "../public/data/v1/evidence.json";
import story from "../src/content/story.json";
import { ruleLines } from "../src/chapters/trustView";
import type { EvidenceDoc } from "../src/data/schema-types";
import { resetSiteData } from "../src/data/useSiteData";
import type { TypesDoc } from "../src/data/schema-types";
import { hasWebGL } from "../src/galaxy/webgl";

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

describe("the result on the first screen", () => {
  test("its pass and miss counts are the locked 2010 rules' own", () => {
    const lines = ruleLines(evidenceJson as unknown as EvidenceDoc).filter((l) => l.passes !== null);
    const passes = lines.filter((l) => l.passes).length;
    const misses = lines.filter((l) => l.passes === false).length;
    expect(story.meet.result).toContain(`${passes} pass (`);
    expect(story.meet.result).toContain(`${misses} misses (`);
  });

  test("links to the test and to whom to contact, keeping the chosen type", () => {
    serveData();
    render(
      <MemoryRouter initialEntries={["/?type=3"]}>
        <MeetThem />
      </MemoryRouter>,
    );
    expect(screen.getByRole("link", { name: story.meet.to_trust }).getAttribute("href")).toBe("/trust?type=3");
    expect(screen.getByRole("link", { name: story.meet.to_contact }).getAttribute("href")).toBe("/try?type=3");
  });
});

describe("readout", () => {
  test("all types, or the chosen one's size and rate", () => {
    expect(readout(types, null)).toBe("Ten customer types from real data. Pick one to light it up.");
    expect(readout(types, 9)).toBe("Retirees: 1,025 customers; 19 in 100 said yes.");
    expect(readout(types, 42)).toBe("Ten customer types from real data. Pick one to light it up.");
  });
});

describe("chapter 1 without WebGL (jsdom has none)", () => {
  function page(entry = "/") {
    let where = "";
    const Probe = () => {
      where = useLocation().search;
      return null;
    };
    render(
      <MemoryRouter initialEntries={[entry]}>
        <MeetThem />
        <Probe />
      </MemoryRouter>,
    );
    return () => where;
  }

  test("jsdom reports no WebGL, so the 3D view is skipped", () => {
    expect(hasWebGL()).toBe(false);
  });

  test("heading, story copy, a note and the type list; picking writes the URL", async () => {
    serveData();
    const search = page("/?type=2");
    expect(screen.getByRole("heading", { level: 1, name: "31,294 customers. Ten kinds of people." })).toBeTruthy();
    expect(screen.getByText("Loading the customers…")).toBeTruthy();
    await waitFor(() => expect(screen.getByRole("list", { name: "The ten customer types" })).toBeTruthy());
    expect(screen.getByText("Young manual workers: 5,153 customers; 6 in 100 said yes.")).toBeTruthy();
    expect(screen.getByText(/can't show the 3D view/)).toBeTruthy();
    expect(document.querySelector("canvas")).toBeNull();
    fireEvent.click(screen.getByRole("button", { name: /Previous responders/ }));
    expect(search()).toBe("?type=10");
    expect(screen.getByText("Previous responders: 617 customers; 55 in 100 said yes.")).toBeTruthy();
  });

  test("a failed load says so", async () => {
    serveData(true);
    page();
    await waitFor(() => expect(screen.getByText(/The data could not load: \/data\/v1\/galaxy\.json: HTTP 404/)).toBeTruthy());
  });

  test("the readout is a polite live region", () => {
    serveData();
    page();
    expect(screen.getByText("Loading the customers…").getAttribute("aria-live")).toBe("polite");
  });
});

describe("chapter 1 wording (owner's decision, 2026-12-03)", () => {
  test("the galaxy's accessible label says customers and customer types", () => {
    // jsdom has no WebGL, so the canvas never renders here; the label is checked in the component's source.
    const source = readFileSync("src/chapters/GalaxyCanvas.tsx", "utf8");
    expect(source).toContain(
      'aria-label="31,294 bank customers as points, gathered into ten customer types. Height shows how likely each type is to say yes."',
    );
    expect(source).not.toContain("persona type");
  });
});
