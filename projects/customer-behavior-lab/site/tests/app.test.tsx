import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { afterEach, describe, expect, test } from "vitest";
import { App, AppRoutes, ChapterLoading } from "../src/App";
import { CHAPTERS } from "../src/app/chapters";
import { pageTitle } from "../src/app/Shell";

afterEach(cleanup);

function at(entry: string) {
  return render(
    <MemoryRouter initialEntries={[entry]}>
      <AppRoutes />
    </MemoryRouter>,
  );
}

describe("the shell", () => {
  test("skip link first, then the chapter bar, then the main landmark", () => {
    at("/");
    const skip = screen.getByRole("link", { name: "Skip to content" });
    expect(skip.getAttribute("href")).toBe("#main");
    const nav = screen.getByRole("navigation", { name: "Chapters" });
    expect(skip.compareDocumentPosition(nav) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    expect(screen.getByRole("main").id).toBe("main");
    expect(within(nav).getAllByRole("link")).toHaveLength(7);
  });

  test("the current chapter is marked, and only that one", () => {
    at("/why");
    const nav = screen.getByRole("navigation", { name: "Chapters" });
    const current = within(nav).getAllByRole("link").filter((a) => a.getAttribute("aria-current") === "page");
    expect(current.map((a) => a.querySelector(".vh")?.textContent)).toEqual(["Chapter 4: Which channel reaches them?"]);
  });

  test("each bar link's accessible name is the whole chapter name, \"Chapter n: name\" (numbers alone mean nothing)", () => {
    at("/");
    const nav = screen.getByRole("navigation", { name: "Chapters" });
    const links = within(nav).getAllByRole("link");
    for (const c of CHAPTERS) expect(within(nav).getByRole("link", { name: `Chapter ${c.n}: ${c.title}` })).toBeTruthy();
    expect(links).toHaveLength(7);
    // The name comes from the link's own words, never an aria-label, so it always contains what the link shows
    // (WCAG 2.5.3; axe's label-content-name-mismatch failed all 7 pages with an aria-label, 2026-12-19).
    expect(links.filter((a) => a.hasAttribute("aria-label"))).toEqual([]);
    expect(within(nav).getByRole("link", { name: "Chapter 5: What would my offer do?" })).toBeTruthy();
  });

  test("a cold link with a trailing slash, as the host serves it, still marks its chapter", () => {
    at("/types/");
    const nav = screen.getByRole("navigation", { name: "Chapters" });
    const current = within(nav).getAllByRole("link").filter((a) => a.getAttribute("aria-current") === "page");
    expect(current.map((a) => a.querySelector(".vh")?.textContent)).toEqual(["Chapter 2: Who says yes?"]);
  });

  test("a byline names who built it and links to the portfolio", () => {
    at("/");
    const footer = screen.getByRole("contentinfo");
    expect(footer.textContent).toContain("Built by Hugo Mota");
    expect(within(footer).getByRole("link", { name: "Portfolio and code" }).getAttribute("href"))
      .toBe("https://github.com/HMotaA/hugo-mota-portfolio");
  });

  test("chapter 1 is current only at /", () => {
    at("/types");
    const first = within(screen.getByRole("navigation", { name: "Chapters" })).getAllByRole("link")[0];
    expect(first?.getAttribute("aria-current")).toBeNull();
  });

  test("every chapter link carries the chosen type", () => {
    at("/types?type=6");
    const hrefs = within(screen.getByRole("navigation", { name: "Chapters" }))
      .getAllByRole("link")
      .map((a) => a.getAttribute("href"));
    expect(hrefs).toEqual(CHAPTERS.map((c) => `${c.path}?type=6`));
  });

  test("without a chosen type, links have no query", () => {
    at("/types?type=99");
    const hrefs = within(screen.getByRole("navigation", { name: "Chapters" }))
      .getAllByRole("link")
      .map((a) => a.getAttribute("href"));
    expect(hrefs).toEqual(CHAPTERS.map((c) => c.path));
  });
});

describe("chapters and cold links", () => {
  test("every chapter is built: none waits for a milestone", () => {
    expect(CHAPTERS.filter((c) => c.arrives !== null)).toEqual([]);
  });

  test("/ shows chapter 1, the galaxy page", () => {
    at("/");
    expect(screen.getByRole("heading", { level: 1, name: "31,294 customers. Ten kinds of people." })).toBeTruthy();
    expect(document.title).toBe("Who are the customers? · Customer Behavior Lab");
  });

  test("/types shows chapter 2, the gallery page", () => {
    at("/types");
    expect(screen.getByRole("heading", { level: 1, name: "Who says yes?" })).toBeTruthy();
    expect(document.title).toBe("Who says yes? · Customer Behavior Lab");
  });

  test("an unknown path shows the not-found page with a way back", () => {
    at("/nowhere");
    expect(screen.getByRole("heading", { level: 1, name: "Page not found" })).toBeTruthy();
    expect(screen.getByRole("link", { name: "Start at chapter 1" }).getAttribute("href")).toBe("/");
    expect(document.title).toBe("Page not found · Customer Behavior Lab");
  });

  test("following a chapter link moves to that chapter", async () => {
    at("/persona");
    fireEvent.click(screen.getByRole("link", { name: "Chapter 7: What's real, what's synthetic?" }));
    expect(await screen.findByRole("heading", { level: 1, name: "Real data says who; a simulation, how; AI, why" })).toBeTruthy();
  });

  test("the loading status shown while a lazy chapter loads", () => {
    render(<ChapterLoading />);
    expect(screen.getByRole("status").textContent).toBe("Loading the chapter…");
  });

  test("chapter 6 loads lazily like 3, 4, 5 and 7", () => {
    at("/trust");
    expect(screen.getByText("Loading the chapter…")).toBeTruthy();
  });

  test("pageTitle", () => {
    expect(pageTitle("/")).toBe("Who are the customers? · Customer Behavior Lab");
    expect(pageTitle("/types/")).toBe("Who says yes? · Customer Behavior Lab");
    expect(pageTitle("/x")).toBe("Page not found · Customer Behavior Lab");
  });

  test("App wraps the routes in a browser router", () => {
    render(<App />);
    expect(screen.getByRole("navigation", { name: "Chapters" })).toBeTruthy();
  });
});
