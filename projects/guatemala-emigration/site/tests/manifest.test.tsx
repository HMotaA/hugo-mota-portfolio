// Tests for site/src/manifest/Manifest.tsx (M8, B-098): the manifest section in every state, with a fake fetch.
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { BLANK_ROWS, Manifest, MANIFEST_PATH, SUPPRESSION_RULE } from "../src/manifest/Manifest";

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
    await screen.findByText(/No group meets the publication rule/);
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
      "Men, 18 to 29 at leaving are the largest group: 57,728 of the 150,278 people who left in 2008 to 2018 " +
        "and were still abroad in 2018, in the 18 departments shown.",
    );
    expect(lead?.nextElementSibling?.firstElementChild?.className).toBe("manifest");
    const note = container.querySelector(".sex-gap");
    expect(lead?.nextElementSibling?.nextElementSibling).toBe(note);
    expect(note?.textContent).toContain("0.59 for everyone, even families with nobody left to list them, and 0.45 for non-citizens");
    expect(note?.textContent).toContain("Fewer women than men left, by an uncertain margin.");
    expect(note?.textContent).toContain("a remittance survey do not clearly point to a narrower gap: counting everyone that each of them covers, they give 0.10 to 0.31");
    expect(note?.textContent).toContain("takes the 18 departments together, so those with more departures weigh more");
    expect(note?.nextElementSibling?.className).toBe("size-warning");
    expect(container.querySelectorAll(".manifest tbody tr")).toHaveLength(10);
    expect(container.querySelectorAll(".size-warning tbody tr")).toHaveLength(3);
    expect(screen.queryByText("Loading the manifest")).toBeNull();
    expect(screen.getByRole("status").textContent).toBe("");
  });

  it("says no group meets the rule and links the suppression code when the file is missing", async () => {
    stubFetch({ status: 404 });
    const { container } = render(<Manifest base="/" />);
    await screen.findByText(/No group meets the publication rule/);
    expect(container.querySelector(".manifest-message")?.textContent).toBe(
      "No group meets the publication rule, so the manifest is empty. The rule is in the suppression code.",
    );
    expect(screen.getByRole("link", { name: "the suppression code" }).getAttribute("href")).toBe(SUPPRESSION_RULE);
    expect(SUPPRESSION_RULE).toBe(
      "https://github.com/HMotaA/hugo-mota-portfolio/blob/feat/guatemala-emigration/projects/guatemala-emigration/src/suppress.py",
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
