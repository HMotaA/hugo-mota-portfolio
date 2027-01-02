// Tests for site/src/desk/Desk.tsx (M8, B-100): the desk section in every state, with a fake fetch.
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { AGENT_RESULTS, BLANK_TICKETS, Desk, DESK_PATH } from "../src/desk/Desk";

const data = readFileSync(resolve(process.cwd(), "public/data/mesa.json"), "utf8");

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

describe("Desk", () => {
  it("reads data/mesa.json from the base path into a section headed Ask the study", async () => {
    const urls = stubFetch({ status: 200, body: data });
    render(<Desk base="/base/" />);
    await screen.findAllByRole("button");
    expect(DESK_PATH).toBe("data/mesa.json");
    expect(urls).toEqual(["/base/data/mesa.json"]);
    const section = screen.getByRole("region", { name: "Ask the study" });
    expect(section.id).toBe("desk");
    expect(section.className).toBe("desk");
  });

  it("shows twelve ticket outlines and a status line while loading", () => {
    vi.stubGlobal("fetch", vi.fn(() => new Promise<Response>(() => undefined)));
    const { container } = render(<Desk base="/" />);
    expect(screen.getByText("Loading the recorded answers")).toBeTruthy();
    expect(screen.getByRole("status").textContent).toBe("");
    const blank = container.querySelector(".desk-blank");
    expect(blank?.getAttribute("aria-hidden")).toBe("true");
    expect(blank?.querySelectorAll(".desk-blank-ticket")).toHaveLength(BLANK_TICKETS);
    expect(BLANK_TICKETS).toBe(12);
    expect(screen.queryByRole("button")).toBeNull();
  });

  it("shows the lead line with the results link and the twelve tickets once loaded", async () => {
    stubFetch({ status: 200, body: data });
    const { container } = render(<Desk base="/" />);
    expect(await screen.findAllByRole("button")).toHaveLength(12);
    expect(container.querySelector(".desk-lead")?.textContent).toBe(
      "Not a live assistant: these 12 answers were recorded from the one sealed run of the study's assistant (a local AI model, run once on questions kept closed until then), which missed 4 of the 7 " +
        "bars set before it ran (missed: exact numbers, right sources, following the wording rules and a valid answer format every " +
        "time). That is a low score: a program that refused every question would have passed four of the seven. A fault in the program may explain some of the 5 answers without a valid format. The answers shown come from the 60 of 80 that passed every automatic check; the 20 that failed are not shown. Answers marked “Reworded” have field names and queries put in plain words, sometimes in the question too. The full " +
        "run and its scores are in the agent results, and the exact recorded text is in the data file.",
    );
    expect(screen.getByRole("link", { name: "the data file" }).getAttribute("href")).toBe("/data/mesa.json");
    expect(screen.getByRole("link", { name: "the agent results" }).getAttribute("href")).toBe(AGENT_RESULTS);
    expect(AGENT_RESULTS).toBe(
      "https://github.com/HMotaA/hugo-mota-portfolio/blob/main/projects/guatemala-emigration/docs/results-agent.md",
    );
    expect(container.querySelector(".desk-lead")?.nextElementSibling?.className).toBe("desk-tickets");
    expect(screen.queryByText("Loading the recorded answers")).toBeNull();
    expect(screen.getByRole("status").textContent).toBe("");
  });

  it("says no answer is published and links the agent results when the file is missing", async () => {
    stubFetch({ status: 404 });
    const { container } = render(<Desk base="/" />);
    await screen.findByText(/No recorded answer is published/);
    expect(container.querySelector(".desk-message")?.textContent).toBe(
      "No recorded answer is published in this build. The run and its scores are in the agent results.",
    );
    expect(screen.getByRole("link", { name: "the agent results" }).getAttribute("href")).toBe(AGENT_RESULTS);
    expect(screen.queryByRole("alert")).toBeNull();
  });

  it("shows one sentence and a retry on a failure, and the retry loads the tickets", async () => {
    const urls = stubFetch({ status: 500 }, { status: 200, body: data });
    render(<Desk base="/" />);
    const alert = await screen.findByRole("alert");
    expect(alert.querySelector("p")?.textContent).toBe("The recorded answers did not load.");
    fireEvent.click(screen.getByRole("button", { name: "Retry" }));
    expect(await screen.findAllByRole("button")).toHaveLength(12);
    expect(screen.queryByRole("alert")).toBeNull();
    expect(urls).toHaveLength(2);
  });
});
