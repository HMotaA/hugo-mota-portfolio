import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { App, SECTIONS } from "../src/App";

describe("App shell (T-803)", () => {
  it("renders the byline, a link back to the portfolio and an empty section list", () => {
    render(<App />);
    expect(screen.getByRole("heading", { level: 1, name: "Guatemala emigration, 2008 to 2018" })).toBeTruthy();
    expect(screen.getByRole("link", { name: "Portfolio" }).getAttribute("href")).toBe(
      "https://github.com/HMotaA/hugo-mota-portfolio",
    );
    expect(screen.getByRole("navigation", { name: "Sections" })).toBeTruthy();
    expect(SECTIONS).toHaveLength(0);
    expect(screen.queryAllByRole("listitem")).toHaveLength(0);
  });
});
