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
    expect(current.map((a) => a.textContent)).toEqual(["4Why they say yes or no"]);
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
  test.each(CHAPTERS.filter((c) => c.arrives !== null).map((c) => [c.path, c] as const))("%s shows its placeholder", async (path, chapter) => {
    at(path);
    expect(await screen.findByRole("heading", { level: 1, name: chapter.title })).toBeTruthy();
    expect(screen.getByText(chapter.question)).toBeTruthy();
    expect(document.querySelector(".eyebrow")?.textContent).toBe(`${chapter.n} · ${chapter.question}`);
    expect(screen.getByText("Coming next")).toBeTruthy();
    expect(document.title).toBe(`${chapter.title} · Customer Behavior Lab`);
  });

  test("/ shows chapter 1, the galaxy page", () => {
    at("/");
    expect(screen.getByRole("heading", { level: 1, name: "31,294 real customers. Ten kinds of people." })).toBeTruthy();
    expect(document.title).toBe("Meet them · Customer Behavior Lab");
  });

  test("/types shows chapter 2, the gallery page", () => {
    at("/types");
    expect(screen.getByRole("heading", { level: 1, name: "Who says yes?" })).toBeTruthy();
    expect(document.title).toBe("Ten kinds of people · Customer Behavior Lab");
  });

  test("an unknown path shows the not-found page with a way back", () => {
    at("/nowhere");
    expect(screen.getByRole("heading", { level: 1, name: "Page not found" })).toBeTruthy();
    expect(screen.getByRole("link", { name: "Start at chapter 1" }).getAttribute("href")).toBe("/");
    expect(document.title).toBe("Page not found · Customer Behavior Lab");
  });

  test("following a chapter link moves to that chapter", async () => {
    at("/persona");
    fireEvent.click(screen.getByRole("link", { name: "7How it's built" }));
    expect(await screen.findByRole("heading", { level: 1, name: "How it's built" })).toBeTruthy();
  });

  test("the loading status shown while a lazy chapter loads", () => {
    render(<ChapterLoading />);
    expect(screen.getByRole("status").textContent).toBe("Loading the chapter…");
  });

  test("chapters 3 and 6 are not lazy: their placeholder shows at once", () => {
    at("/persona");
    expect(screen.getByRole("heading", { level: 1, name: "What the numbers can't see" })).toBeTruthy();
    cleanup();
    at("/trust");
    expect(screen.getByRole("heading", { level: 1, name: "Can we trust it?" })).toBeTruthy();
  });

  test("pageTitle", () => {
    expect(pageTitle("/")).toBe("Meet them · Customer Behavior Lab");
    expect(pageTitle("/types/")).toBe("Ten kinds of people · Customer Behavior Lab");
    expect(pageTitle("/x")).toBe("Page not found · Customer Behavior Lab");
  });

  test("App wraps the routes in a browser router", () => {
    render(<App />);
    expect(screen.getByRole("navigation", { name: "Chapters" })).toBeTruthy();
  });
});
