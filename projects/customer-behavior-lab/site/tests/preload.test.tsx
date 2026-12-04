/** A chapter opened directly gets its code before the first render, so React's Suspense fallback throttle (about
 * 300 ms) never delays its text (B-054, from CI's Lighthouse gate on /try). Its own file: preloading is module state. */
import { cleanup, render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { afterEach, describe, expect, test } from "vitest";
import { AppRoutes, CHAPTER_CODE, preloadChapter, routePath } from "../src/App";

afterEach(cleanup);

function at(entry: string) {
  return render(
    <MemoryRouter initialEntries={[entry]}>
      <AppRoutes />
    </MemoryRouter>,
  );
}

describe("routePath", () => {
  test("drops trailing slashes but keeps the root", () => {
    expect(routePath("/try/")).toBe("/try");
    expect(routePath("/try")).toBe("/try");
    expect(routePath("/built//")).toBe("/built");
    expect(routePath("/")).toBe("/");
  });
});

describe("preloadChapter", () => {
  test("the lazy chapters are 3 to 7", () => {
    expect(Object.keys(CHAPTER_CODE).sort()).toEqual(["/built", "/persona", "/trust", "/try", "/why"]);
  });

  test("a path that is not a lazy chapter resolves and does nothing", async () => {
    await expect(preloadChapter("/")).resolves.toBeUndefined();
    await expect(preloadChapter("/nowhere")).resolves.toBeUndefined();
  });

  test("a preloaded chapter renders at once, with no loading status", async () => {
    await preloadChapter("/built/");
    at("/built");
    expect(screen.getByRole("heading", { level: 1, name: "How it's built" })).toBeTruthy();
    expect(screen.queryByText("Loading the chapter…")).toBeNull();
  });

  test("a chapter that was not preloaded still loads lazily", () => {
    at("/why");
    expect(screen.getByText("Loading the chapter…")).toBeTruthy();
  });

  test("a failed load never throws: the chapter falls back to loading lazily", async () => {
    const original = CHAPTER_CODE["/why"];
    CHAPTER_CODE["/why"] = () => Promise.reject(new Error("offline"));
    try {
      await expect(preloadChapter("/why")).resolves.toBeUndefined();
    } finally {
      if (original) CHAPTER_CODE["/why"] = original;
    }
    at("/why");
    expect(screen.getByText("Loading the chapter…")).toBeTruthy();
  });
});
