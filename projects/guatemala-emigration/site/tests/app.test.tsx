import { cleanup, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { App, SECTIONS, STORYLINE } from "../src/App";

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
    expect(SECTIONS).toEqual([
      { id: "board", title: "Departures" },
      { id: "map", title: "Where and when" },
      { id: "manifest", title: "Who left" },
      { id: "desk", title: "Ask the study" },
      { id: "findings", title: "Findings" },
      { id: "limits", title: "Limits and method" },
    ]);
    expect(screen.getByRole("link", { name: "Limits and method" }).getAttribute("href")).toBe("#limits");
    expect(screen.getByRole("link", { name: "Findings" }).getAttribute("href")).toBe("#findings");
    expect(screen.getByRole("link", { name: "Ask the study" }).getAttribute("href")).toBe("#desk");
    expect(screen.getByRole("link", { name: "Departures" }).getAttribute("href")).toBe("#board");
    expect(screen.getByRole("link", { name: "Who left" }).getAttribute("href")).toBe("#manifest");
    expect(screen.getByRole("link", { name: "Where and when" }).getAttribute("href")).toBe("#map");
  });

  it("ends with the byline and a trail back to the portfolio, where only this study is the current page", () => {
    vi.stubGlobal("fetch", vi.fn(() => Promise.resolve(new Response("", { status: 404 }))));
    const { container } = render(<App />);
    expect(container.querySelector("footer > p")?.textContent).toBe("By Hugo Mota, Senior Product Manager.");
    const credit = container.querySelector("footer > p + p");
    expect(credit?.textContent).toBe(
      "Sources: INE Guatemala, 2002 and 2018 censuses. Municipal boundaries: geoBoundaries (Runfola et al. 2020), from " +
        "CONRED and OCHA, CC BY 3.0 IGO; dissolved to 2002 municipalities and to departments by this study.",
    );
    expect(credit?.querySelector("a")?.getAttribute("href")).toBe("https://creativecommons.org/licenses/by/3.0/igo/");
    const trail = screen.getByRole("navigation", { name: "Breadcrumb" });
    expect(trail.parentElement?.tagName).toBe("FOOTER");
    expect([...trail.querySelectorAll("ol > li > a")].map((a) => a.textContent)).toEqual([
      "Portfolio",
      "Guatemala emigration",
    ]);
    const current = container.querySelectorAll('[aria-current="page"]');
    expect(current.length).toBe(1);
    expect(current[0]?.textContent).toBe("Guatemala emigration");
    expect(current[0]?.getAttribute("href")).toBe("/");
    expect(trail.contains(current[0] ?? null)).toBe(true);
    // The section links mark a place in the page, not a page (section-nav.test.tsx).
    expect(screen.getByRole("navigation", { name: "Sections" }).querySelector('[aria-current="page"]')).toBeNull();
  });

  it("states the storyline under the title", () => {
    vi.stubGlobal("fetch", vi.fn(() => Promise.resolve(new Response("", { status: 404 }))));
    const { container } = render(<App />);
    expect(STORYLINE).toBe(
      "Emigration is uneven across Guatemala. No model built on 2002 conditions predicted where people left in 2008 to " +
        "2018 detectably better than each department's earlier emigration, itself a weak guide.",
    );
    const lede = container.querySelector("header > .lede");
    expect(lede?.className).toBe("lede");
    expect(lede?.textContent).toBe(STORYLINE);
  });

  it("puts the board first, then the map, then the manifest, then the desk, then the findings, then the limits, and the board loads from the site's base path", async () => {
    const f = vi.fn(() => Promise.resolve(new Response("", { status: 404 })));
    vi.stubGlobal("fetch", f);
    const { container } = render(<App />);
    const ids = [...container.querySelectorAll("main > section")].map((s) => s.id);
    expect(ids).toEqual(["board", "map", "manifest", "desk", "findings", "limits"]);
    expect(container.querySelector("main")?.firstElementChild?.id).toBe("board");
    await waitFor(() => expect(container.querySelector(".board-empty")).not.toBeNull());
    expect(f.mock.calls.map((c) => (c as unknown[])[0])).toContain("/data/tablero.json");
  });

  it("places the scroll map section after the board and loads from the site's base path", async () => {
    const f = vi.fn(() => Promise.resolve(new Response("", { status: 404 })));
    vi.stubGlobal("fetch", f);
    const { container } = render(<App />);
    const section = container.querySelector("main > section#map");
    expect(section?.previousElementSibling?.id).toBe("board");
    await waitFor(() => expect(container.querySelector(".map-message")).not.toBeNull());
    expect(f.mock.calls.map((c) => (c as unknown[])[0])).toContain("/geo/muni2002.topo.json");
  });

  it("opens with a skip link to the main content, before the title", () => {
    vi.stubGlobal("fetch", vi.fn(() => Promise.resolve(new Response("", { status: 404 }))));
    const { container } = render(<App />);
    const first = container.firstElementChild;
    expect(first?.tagName).toBe("A");
    expect(first?.className).toBe("skip-link");
    expect(first?.textContent).toBe("Skip to the content");
    expect(first?.getAttribute("href")).toBe("#content");
    expect(first?.nextElementSibling?.tagName).toBe("HEADER");
    expect(container.querySelector("main")?.id).toBe("content");
    // The section links come before main, so the skip link passes them (M9).
    const nav = screen.getByRole("navigation", { name: "Sections" });
    expect(nav.previousElementSibling?.tagName).toBe("HEADER");
    expect(nav.nextElementSibling?.id).toBe("content");
  });
});
