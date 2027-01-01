// @vitest-environment node
// The tab's icon is a file of the site, linked in the page, and drawn only in the design's colours.
import { readFileSync } from "node:fs";
import { expect, it } from "vitest";

const read = (file: string) => readFileSync(file, "utf8");

it("is linked from the page", () => {
  expect(read("index.html")).toContain('<link rel="icon" href="/favicon.svg" type="image/svg+xml" />');
});

it("uses the ink, surface and accent tokens and no other colour or word", () => {
  const icon = read("public/favicon.svg");
  const token = (name: string) => new RegExp(`--${name}: (#[0-9a-f]{6});`).exec(read("src/tokens.css"))?.[1];
  const colours = [...icon.matchAll(/fill="([^"]*)"/g)].map((m) => m[1]);
  expect(new Set(colours)).toEqual(new Set(["ink", "surface", "accent"].map(token)));
  expect(icon).not.toMatch(/<text|<title|style=|stroke/);
});
