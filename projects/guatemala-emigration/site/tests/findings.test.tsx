// Tests for site/src/findings/Findings.tsx (M8, B-106): the findings section in every state, with a fake fetch.
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { BLANK_FINDINGS, Findings, FINDINGS_PATH, LEAD } from "../src/findings/Findings";
import { DOCS } from "../src/findings/words";

const data = readFileSync(resolve(process.cwd(), "public/data/hallazgos.json"), "utf8");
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

describe("Findings", () => {
  it("reads data/hallazgos.json from the base path into a section headed What the study found, and how sure", async () => {
    const urls = stubFetch({ status: 200, body: data });
    render(<Findings base="/base/" />);
    await screen.findByText("No stable types of municipality");
    expect(FINDINGS_PATH).toBe("data/hallazgos.json");
    expect(urls).toEqual(["/base/data/hallazgos.json"]);
    const section = screen.getByRole("region", { name: "What the study found, and how sure" });
    expect(section.id).toBe("findings");
    expect(section.className).toBe("findings");
  });

  it("shows six outlines, a status line and the ecological sentence while loading", () => {
    vi.stubGlobal("fetch", vi.fn(() => new Promise<Response>(() => undefined)));
    const { container } = render(<Findings base="/" />);
    expect(screen.getByText("Loading the findings")).toBeTruthy();
    expect(screen.getByRole("status").textContent).toBe("");
    const blank = container.querySelector(".findings-blank");
    expect(blank?.getAttribute("aria-hidden")).toBe("true");
    expect(blank?.querySelectorAll(".findings-blank-item")).toHaveLength(BLANK_FINDINGS);
    expect(BLANK_FINDINGS).toBe(6);
    expect(container.querySelector(".ecological")?.textContent).toBe(ECOLOGICAL);
  });

  it("shows the lead, then the six findings, then the ecological sentence once loaded", async () => {
    stubFetch({ status: 200, body: data });
    const { container } = render(<Findings base="/" />);
    await screen.findByText("No stable types of municipality");
    expect(LEAD).toBe(
      "Six findings, each with its number, its interval where it has one, and how firm it is by the rules " +
        "written before the results and the checks run after them. “Computed after” marks a number worked out once the results were known, and “exploratory” one that answers a question asked only then. Each links to the document it comes from.",
    );
    const section = container.querySelector("section");
    expect([...(section?.children ?? [])].map((c) => c.className || c.tagName)).toEqual([
      "H2",
      "visually-hidden",
      "findings-lead",
      "findings-list",
      "group-note",
      "ecological",
    ]);
    expect(container.querySelector(".findings-lead")?.textContent).toBe(LEAD);
    expect(container.querySelectorAll("article.finding")).toHaveLength(6);
    expect(screen.queryByText("Loading the findings")).toBeNull();
    expect(screen.getByRole("status").textContent).toBe("");
  });

  it("says no finding is published and links the documents when the file is missing", async () => {
    stubFetch({ status: 404 });
    const { container } = render(<Findings base="/" />);
    await screen.findByText(/No finding is published/);
    expect(container.querySelector(".findings-message")?.textContent).toBe(
      "No finding is published in this build. The results are in the study's documents.",
    );
    expect(screen.getByRole("link", { name: "the study's documents" }).getAttribute("href")).toBe(DOCS);
    expect(container.querySelector(".ecological")?.textContent).toBe(ECOLOGICAL);
  });

  it("shows one sentence and a retry on a failure, and the retry loads the findings", async () => {
    const urls = stubFetch({ status: 500 }, { status: 200, body: data });
    const { container } = render(<Findings base="/" />);
    const alert = await screen.findByRole("alert");
    expect(alert.querySelector("p")?.textContent).toBe("The findings did not load.");
    expect(container.querySelector(".ecological")?.textContent).toBe(ECOLOGICAL);
    fireEvent.click(screen.getByRole("button", { name: "Retry" }));
    await screen.findByText("No stable types of municipality");
    expect(screen.queryByRole("alert")).toBeNull();
    expect(urls).toHaveLength(2);
  });
});
