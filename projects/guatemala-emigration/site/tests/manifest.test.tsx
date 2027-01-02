// Tests for site/src/manifest/Manifest.tsx (M8, B-098): the manifest section in every state, with a fake fetch.
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { BLANK_ROWS, Manifest, MANIFEST_PATH } from "../src/manifest/Manifest";
import { SEX_GAP_SOURCE } from "../src/manifest/ManifestTable";

const data = readFileSync(resolve(process.cwd(), "public/data/manifiesto.json"), "utf8");
const ECOLOGICAL = "These are municipal patterns, not facts about any person or household.";

/** Replaces the global fetch with one that answers each call with the next of `answers` (the last one repeats). */
function stubFetch(...answers: { status: number; body?: string }[]) {
  const urls: string[] = [];
  vi.stubGlobal(
    "fetch",
    vi.fn((url: string) => {
      const a = answers[Math.min(urls.length, answers.length - 1)] ?? { status: 404 };
      urls.push(url);
      return Promise.resolve(new Response(a.body ?? "", { status: a.status }));
    }),
  );
  return urls;
}

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

describe("Manifest", () => {
  it("reads data/manifiesto.json from the base path", async () => {
    const urls = stubFetch({ status: 200, body: data });
    render(<Manifest base="/base/" />);
    await screen.findAllByRole("table");
    expect(MANIFEST_PATH).toBe("data/manifiesto.json");
    expect(urls).toEqual(["/base/data/manifiesto.json"]);
  });

  it("is a labelled section with the heading Who left and the ecological sentence in every state", async () => {
    stubFetch({ status: 404 });
    const { container } = render(<Manifest base="/" />);
    const section = screen.getByRole("region", { name: "Who left" });
    expect(section.id).toBe("manifest");
    expect(section.className).toBe("manifest-section");
    expect(screen.getByText(ECOLOGICAL).className).toBe("ecological");
    await screen.findByText(/The data for this section is missing from this build/);
    expect(container.querySelector(".ecological")?.textContent).toBe(ECOLOGICAL);
  });

  it("shows ten blank rows and a status line while loading", () => {
    vi.stubGlobal("fetch", vi.fn(() => new Promise<Response>(() => undefined)));
    const { container } = render(<Manifest base="/" />);
    expect(screen.getByText("Loading the manifest")).toBeTruthy();
    expect(screen.getByRole("status").textContent).toBe("");
    const blank = container.querySelector(".manifest-blank");
    expect(blank?.getAttribute("aria-hidden")).toBe("true");
    expect(blank?.querySelectorAll(".manifest-blank-row")).toHaveLength(BLANK_ROWS);
    expect(BLANK_ROWS).toBe(10);
    expect(screen.queryByRole("table")).toBeNull();
  });

  it("shows the lead sentence, the manifest, the note on women and men and the size warning, in that order, once loaded", async () => {
    stubFetch({ status: 200, body: data });
    const { container } = render(<Manifest base="/" />);
    await screen.findAllByRole("table");
    const lead = container.querySelector(".manifest-lead");
    expect(lead?.textContent).toBe(
      "Men, 18 to 29 at leaving are the largest group: 57,728 of the 150,278 people whom households listed as having left in 2008 to 2018 " +
        "and still being abroad in 2018, in the 18 departments shown.",
    );
    expect(lead?.nextElementSibling?.firstElementChild?.className).toBe("manifest");
    const note = container.querySelector(".sex-gap");
    expect(lead?.nextElementSibling?.nextElementSibling).toBe(note);
    expect(note?.textContent).toContain("Fewer women than men left, by an uncertain margin.");
    expect(note?.textContent).toContain(
      "0.10 for people returned from the US, 0.71 for adults aged 26–59 in the US survey, ages and years matched.",
    );
    expect(note?.textContent).toContain("If the survey is right, the gap is narrower; if not, perhaps near ours or wider. We cannot tell which. Size and cause stay open (added after the results).");
    expect(note?.textContent).toContain("These are odds, not shares: women were 21.5% of those listed with a year.");
    expect(note?.textContent).toContain("Three other sources, and one group in that survey, lie close to the census (0.25 to 0.31).");
    expect((note?.textContent ?? "").split(/\s+/).length).toBeLessThanOrEqual(125);
    expect(note?.querySelector("a")?.getAttribute("href")).toBe(SEX_GAP_SOURCE);
    expect(SEX_GAP_SOURCE).toMatch(/docs\/checks\/external-validation\/README\.md$/);
    expect(note?.nextElementSibling?.className).toBe("size-warning");
    expect(container.querySelector(".group-note + .ecological")).not.toBeNull();
    expect(container.querySelector(".group-note")?.textContent).toContain("describe groups, not any one person or household");
    expect(container.querySelectorAll(".manifest tbody tr")).toHaveLength(10);
    expect(container.querySelectorAll(".size-warning tbody tr")).toHaveLength(3);
    expect(screen.queryByText("Loading the manifest")).toBeNull();
    expect(screen.getByRole("status").textContent).toBe("");
  });

  it("says the data is missing, not that no group can be published, when the file is missing", async () => {
    stubFetch({ status: 404 });
    const { container } = render(<Manifest base="/" />);
    await screen.findByText(/The data for this section is missing from this build/);
    expect(container.querySelector(".manifest-message")?.textContent).toBe(
      "The data for this section is missing from this build, so the manifest cannot be shown. The tables behind it are in the project repository.",
    );
    expect(screen.getByRole("link", { name: "project repository" }).getAttribute("href")).toBe(
      "https://github.com/HMotaA/hugo-mota-portfolio",
    );
    expect(screen.queryByRole("alert")).toBeNull();
  });

  it("shows one sentence and a retry on a failure, and the retry loads the manifest", async () => {
    const urls = stubFetch({ status: 500 }, { status: 200, body: data });
    render(<Manifest base="/" />);
    const alert = await screen.findByRole("alert");
    expect(alert.querySelector("p")?.textContent).toBe("The manifest did not load.");
    fireEvent.click(screen.getByRole("button", { name: "Retry" }));
    expect(await screen.findAllByRole("table")).toHaveLength(2);
    expect(screen.queryByRole("alert")).toBeNull();
    expect(urls).toHaveLength(2);
  });
});
