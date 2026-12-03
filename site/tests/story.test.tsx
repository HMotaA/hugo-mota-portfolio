import { cleanup, render, screen, within } from "@testing-library/react";
import { readFileSync } from "node:fs";
import { MemoryRouter } from "react-router";
import { afterEach, describe, expect, test } from "vitest";
import { ChapterPlaceholder } from "../src/app/ChapterPlaceholder";
import { chapterNumber } from "../src/app/chapters";
import { NextChapter } from "../src/app/NextChapter";
import story from "../src/content/story.json";

afterEach(cleanup);

const at = (entry: string, node: React.ReactNode) => render(<MemoryRouter initialEntries={[entry]}>{node}</MemoryRouter>);

describe("the story's content", () => {
  test("states the owner's Big Idea, the same as the story spine", () => {
    const spine = JSON.parse(readFileSync("audit/story-spine.json", "utf8")) as { big_idea: string };
    expect(story.big_idea).toBe(spine.big_idea);
  });

  test("a hand-off line for chapters 1 to 6, each a question or a turn", () => {
    expect(Object.keys(story.next)).toEqual(["1", "2", "3", "4", "5", "6"]);
    for (const line of Object.values(story.next)) expect(line).toMatch(/\?|But /);
  });

  test("no milestone codes or replaced words in the story's text", () => {
    const text = JSON.stringify(story);
    for (const word of ["M5", "M6", "decision B", "group", "segment"]) expect(text).not.toContain(word);
  });
});

describe("NextChapter", () => {
  test.each([1, 2, 3, 4, 5, 6])("chapter %i hands off to the next, keeping the chosen type", (n) => {
    at("/x?type=4", <NextChapter from={n} />);
    const nav = screen.getByRole("navigation", { name: "Next chapter" });
    const next = chapterNumber(n + 1);
    expect(within(nav).getByText(story.next[String(n) as keyof typeof story.next])).toBeTruthy();
    const link = within(nav).getByRole("link");
    expect(link.textContent).toBe(`Chapter ${next.n}: ${next.title} →`);
    expect(link.getAttribute("href")).toBe(`${next.path}?type=4`);
  });

  test("without a chosen type the link has no query", () => {
    at("/x", <NextChapter from={1} />);
    expect(screen.getByRole("link").getAttribute("href")).toBe("/types");
  });

  test("the last chapter hands off to nothing", () => {
    at("/built", <NextChapter from={7} />);
    expect(screen.queryByRole("navigation")).toBeNull();
  });
});

describe("placeholders tell the story", () => {
  test.each([3, 6])("chapter %i: its question, the story it will tell, Coming next, and the hand-off", (n) => {
    at("/x", <ChapterPlaceholder chapter={chapterNumber(n)} />);
    const teasers = Array.from(document.querySelectorAll(".teaser")).map((p) => p.textContent);
    expect(teasers).toEqual(story.placeholders[String(n) as keyof typeof story.placeholders]);
    expect(screen.getByText("Coming next")).toBeTruthy();
    expect(screen.getByRole("navigation", { name: "Next chapter" })).toBeTruthy();
  });

  test("chapter 3 carries the story's 'but' in the owner's terms", () => {
    at("/x", <ChapterPlaceholder chapter={chapterNumber(3)} />);
    expect(screen.getByText(/But it can't see the person/)).toBeTruthy();
    expect(screen.getByText(/AI simulates each customer as a persona, from who they are/)).toBeTruthy();
  });
});
