/** B-101: a "Chapters" button opens the list of all seven numbered names, at every width (three cold readers couldn't
 * find chapter 5 from the numbers alone, 2026-12-19). A real button with aria-expanded, keyboard and Escape. */
import { act, cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { afterEach, describe, expect, test } from "vitest";
import { AppRoutes } from "../src/App";
import { CHAPTERS } from "../src/app/chapters";

afterEach(cleanup);

function at(entry: string) {
  return render(
    <MemoryRouter initialEntries={[entry]}>
      <AppRoutes />
    </MemoryRouter>,
  );
}

const nav = () => screen.getByRole("navigation", { name: "Chapters" });
const button = () => within(nav()).getByRole("button", { name: "All chapters" });

describe("the Chapters menu", () => {
  test("a real button, closed at first: aria-expanded false, no list", () => {
    at("/types");
    expect(button().tagName).toBe("BUTTON");
    expect(button().getAttribute("type")).toBe("button");
    expect(button().getAttribute("aria-expanded")).toBe("false");
    expect(button().getAttribute("aria-controls")).toBe("chapter-menu");
    expect(within(nav()).queryByRole("list")).toBeNull();
  });

  test("one click lists all seven names in order, each link named by its visible words", () => {
    at("/types");
    fireEvent.click(button());
    expect(button().getAttribute("aria-expanded")).toBe("true");
    const list = within(nav()).getByRole("list");
    expect(list.id).toBe("chapter-menu");
    const links = within(list).getAllByRole("link");
    expect(links.map((a) => a.textContent)).toEqual(CHAPTERS.map((c) => `${c.n}. ${c.title}`));
    expect(links.filter((a) => a.hasAttribute("aria-label"))).toEqual([]);
    expect(within(list).getByRole("link", { name: "5. What would my offer do?" })).toBeTruthy();
  });

  test("the current chapter is marked in the list too", () => {
    at("/why");
    fireEvent.click(button());
    const marked = within(within(nav()).getByRole("list"))
      .getAllByRole("link")
      .filter((a) => a.getAttribute("aria-current") === "page");
    expect(marked.map((a) => a.textContent)).toEqual(["4. Which channel reaches them?"]);
  });

  test("a second click closes it", () => {
    at("/types");
    fireEvent.click(button());
    fireEvent.click(button());
    expect(button().getAttribute("aria-expanded")).toBe("false");
    expect(within(nav()).queryByRole("list")).toBeNull();
  });

  test("Escape closes it and puts focus back on the button", () => {
    at("/types");
    fireEvent.click(button());
    act(() => {
      document.body.focus();
    });
    fireEvent.keyDown(document, { key: "Escape" });
    expect(within(nav()).queryByRole("list")).toBeNull();
    expect(document.activeElement).toBe(button());
  });

  test("following a link in the list goes to that chapter, keeps the type, and closes the list", async () => {
    at("/types?type=3");
    fireEvent.click(button());
    const link = within(within(nav()).getByRole("list")).getByRole("link", { name: "5. What would my offer do?" });
    expect(link.getAttribute("href")).toBe("/try?type=3");
    fireEvent.click(link);
    expect(await screen.findByRole("heading", { level: 1 })).toBeTruthy();
    expect(within(nav()).queryByRole("list")).toBeNull();
    const current = within(nav()).getAllByRole("link").filter((a) => a.getAttribute("aria-current") === "page");
    expect(current.map((a) => a.querySelector(".vh")?.textContent)).toEqual(["Chapter 5: What would my offer do?"]);
  });
});
