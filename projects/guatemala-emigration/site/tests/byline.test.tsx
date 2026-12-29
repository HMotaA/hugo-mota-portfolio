// The first screen's byline (M10, proposal B): the author, one line on the method and the link to it.
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { cleanup, render } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { App } from "../src/App";

const css = readFileSync(resolve(process.cwd(), "src/styles.css"), "utf8");

function renderApp(): HTMLElement {
  vi.stubGlobal("fetch", vi.fn(() => Promise.resolve(new Response("", { status: 404 }))));
  return render(<App />).container;
}

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

describe("the byline", () => {
  it("names the author and the method right under the opening sentence, and claims only what the rules audit found", () => {
    const byline = renderApp().querySelector("header > .lede + .byline");
    expect(byline?.textContent).toBe(
      "By Hugo Mota, Senior Product Manager. Built from the 2002 and 2018 censuses of Guatemala; the study's own " +
        "audit found each rule it checked committed before its results, and lists the exceptions. Method",
    );
    // Commit order cannot show when a result was read, nor a run that was never committed.
    expect(byline?.textContent).not.toMatch(/were read|every rule|proves/);
  });

  it("links to the section that says the same in full, with its limits, and starts with the footer's name and role", () => {
    const page = renderApp();
    const link = page.querySelector(".byline a");
    expect(link?.getAttribute("href")).toBe("#limits");
    const full = page.querySelector("section#limits .limits-lead")?.textContent ?? "";
    expect(full).toContain("found each rule it checked committed before its results, and lists the exceptions");
    expect(full).toContain("cannot show");
    const author = page.querySelector("footer > p")?.textContent ?? "missing";
    expect(page.querySelector(".byline")?.textContent.startsWith(author)).toBe(true);
  });

  it("keeps only the author and the link on phones: the method sentence is in the section it links to", () => {
    expect(renderApp().querySelector(".byline > .byline-method")?.textContent).toMatch(/^Built from .* exceptions\.$/);
    expect(css).toMatch(/@media \(max-width: 600px\) \{\s*\.byline-method \{\s*display: none;/);
  });

  it("is the base byline: small type in muted ink", () => {
    const rule = /\.byline \{([^}]*)\}/.exec(css)?.[1] ?? "";
    expect(rule).toContain("font-size: var(--font-small-size);");
    expect(rule).toContain("color: var(--ink-muted);");
  });
});
