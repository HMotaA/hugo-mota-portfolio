import { act, renderHook } from "@testing-library/react";
import type { ReactNode } from "react";
import { MemoryRouter, useLocation } from "react-router";
import { describe, expect, test } from "vitest";
import { CHAPTERS, chapterByPath } from "../src/app/chapters";
import { parseTypeParam, useSelectedType, withType } from "../src/app/selectedType";

describe("chapters", () => {
  test("seven chapters in reading order with unique paths", () => {
    expect(CHAPTERS.map((c) => c.n)).toEqual([1, 2, 3, 4, 5, 6, 7]);
    expect(CHAPTERS.map((c) => c.path)).toEqual(["/", "/types", "/persona", "/why", "/try", "/trust", "/built"]);
    expect(new Set(CHAPTERS.map((c) => c.path)).size).toBe(7);
  });

  test("questions word for word from the plan, and which chapters are built", () => {
    expect(CHAPTERS.map((c) => c.question)).toEqual([
      "Who are the bank's customers?", "Who says yes?", "Why does a 30% customer still say no?",
      "Where does the offer lose people?", "What would my offer do?", "Does it hold up?", "What's real, what's synthetic?",
    ]);
    expect(CHAPTERS.filter((c) => c.arrives === null).map((c) => c.n)).toEqual([1, 2, 3, 4, 5, 7]);
  });

  test("chapterByPath ignores a trailing slash and knows nothing else", () => {
    expect(chapterByPath("/")?.n).toBe(1);
    expect(chapterByPath("/types")?.n).toBe(2);
    expect(chapterByPath("/types/")?.n).toBe(2);
    expect(chapterByPath("/built//")?.n).toBe(7);
    expect(chapterByPath("/nope")).toBeUndefined();
    expect(chapterByPath("/Types")).toBeUndefined();
    expect(chapterByPath("")).toBeUndefined();
  });
});

describe("parseTypeParam", () => {
  test.each([["1", 1], ["9", 9], ["10", 10]])("%s is type %d", (value, type) => {
    expect(parseTypeParam(value)).toBe(type);
  });
  test.each([null, "", "0", "11", "01", "-1", "+3", "3.0", " 3", "3 ", "1e1", "abc"])("%s is no type", (value) => {
    expect(parseTypeParam(value)).toBeNull();
  });
});

describe("withType", () => {
  test("sets, replaces and removes the type, keeping other parameters", () => {
    expect(withType("", 3)).toBe("?type=3");
    expect(withType("?type=3", 10)).toBe("?type=10");
    expect(withType("?a=1&type=3&b=2", 4)).toBe("?a=1&type=4&b=2");
    expect(withType("?a=1&type=3", null)).toBe("?a=1");
    expect(withType("?type=3", null)).toBe("");
    expect(withType("", null)).toBe("");
  });
});

describe("useSelectedType", () => {
  function setup(entry: string) {
    const wrapper = ({ children }: { children: ReactNode }) => (
      <MemoryRouter initialEntries={[entry]}>{children}</MemoryRouter>
    );
    return renderHook(() => ({ state: useSelectedType(), location: useLocation() }), { wrapper });
  }

  test("reads the type from a cold link", () => {
    expect(setup("/types?type=7").result.current.state[0]).toBe(7);
    expect(setup("/types?type=12").result.current.state[0]).toBeNull();
    expect(setup("/").result.current.state[0]).toBeNull();
  });

  test("writes the type to the URL and clears it", () => {
    const { result } = setup("/types?lang=en");
    act(() => result.current.state[1](4));
    expect(result.current.state[0]).toBe(4);
    expect(result.current.location.search).toBe("?lang=en&type=4");
    expect(result.current.location.pathname).toBe("/types");
    act(() => result.current.state[1](null));
    expect(result.current.state[0]).toBeNull();
    expect(result.current.location.search).toBe("?lang=en");
  });
});
