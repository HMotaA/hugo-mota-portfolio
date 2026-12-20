import { cleanup, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { App, SECTIONS } from "../src/App";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

describe("App shell", () => {
  it("renders the byline, a link back to the portfolio and the section list", () => {
    vi.stubGlobal("fetch", vi.fn(() => Promise.resolve(new Response("", { status: 404 }))));
    render(<App />);
    expect(screen.getByRole("heading", { level: 1, name: "Guatemala emigration, 2008 to 2018" })).toBeTruthy();
    expect(screen.getByRole("link", { name: "Portfolio" }).getAttribute("href")).toBe(
      "https://github.com/HMotaA/hugo-mota-portfolio",
    );
    expect(screen.getByRole("navigation", { name: "Sections" })).toBeTruthy();
    expect(SECTIONS).toEqual([{ id: "map", title: "Where and when" }]);
    expect(screen.getByRole("link", { name: "Where and when" }).getAttribute("href")).toBe("#map");
  });

  it("places the scroll map section after the nav and loads from the site's base path", async () => {
    const f = vi.fn(() => Promise.resolve(new Response("", { status: 404 })));
    vi.stubGlobal("fetch", f);
    const { container } = render(<App />);
    const section = container.querySelector("main > section#map");
    expect(section?.previousElementSibling?.tagName).toBe("NAV");
    await waitFor(() => expect(container.querySelector(".map-message")).not.toBeNull());
    expect(f.mock.calls.map((c) => (c as unknown[])[0])).toContain("/geo/muni2002.topo.json");
  });
});
