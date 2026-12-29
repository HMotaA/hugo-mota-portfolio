// Self-hosted fonts (M8 finishing, B-111): the three families the tokens name are loaded from files in the repo.
import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { describe, expect, it } from "vitest";

const read = (p: string) => readFileSync(resolve(process.cwd(), p), "utf8");
const RANGE =
  "U+0000-00FF, U+0131, U+0152-0153, U+02BB-02BC, U+02C6, U+02DA, U+02DC, U+0304, U+0308, U+0329, U+2000-206F, " +
  "U+20AC, U+2122, U+2191, U+2193, U+2212, U+2215, U+FEFF, U+FFFD";
const face = (family: string, weight: string, file: string) =>
  `@font-face {\n  font-family: "${family}";\n  font-style: normal;\n  font-weight: ${weight};\n` +
  `  font-display: swap;\n  src: url("./fonts/${file}") format("woff2");\n  unicode-range: ${RANGE};\n}\n`;

describe("fonts.css", () => {
  const fontsCss = () => read("src/fonts.css");

  it("declares exactly the three faces, with swap and the latin range", () => {
    const css = fontsCss();
    expect(css).toContain(face("Epilogue", "100 900", "epilogue-latin.woff2"));
    expect(css).toContain(face("Inter", "100 900", "inter-latin.woff2"));
    expect(css).toContain(face("IBM Plex Mono", "500", "ibm-plex-mono-500-latin.woff2"));
    expect(css.match(/@font-face/g)).toHaveLength(3);
    expect(css).not.toMatch(/https?:|googleapis|gstatic/);
    expect(css.endsWith("}\n")).toBe(true);
  });

  it("points only at committed files whose hashes match SHA256SUMS", () => {
    const css = fontsCss();
    const sums = read("src/fonts/SHA256SUMS")
      .trim()
      .split("\n")
      .map((l) => l.split(/\s+/));
    expect(sums).toHaveLength(3);
    const urls = [...css.matchAll(/url\("\.\/fonts\/([^"]+)"\)/g)].map((m) => m[1]);
    expect(urls.sort()).toEqual(sums.map((s) => s[1]).sort());
    for (const [hash, file] of sums) {
      const bytes = readFileSync(resolve(process.cwd(), "src/fonts", file ?? ""));
      expect(createHash("sha256").update(bytes).digest("hex")).toBe(hash);
    }
  });

  it("covers the first family of every font stack in the tokens", () => {
    const css = fontsCss();
    const tokens = read("src/tokens.css");
    const firsts = new Set([...tokens.matchAll(/--font-[a-z-]+-family: "([^"]+)"/g)].map((m) => m[1]));
    expect([...firsts].sort()).toEqual(["Epilogue", "IBM Plex Mono", "Inter"]);
    for (const f of firsts) expect(css).toContain(`font-family: "${f}";`);
  });
});

describe("loading", () => {
  it("imports fonts.css before the tokens", () => {
    const main = read("src/main.tsx");
    expect(main).toContain('import "./fonts.css";\nimport "./tokens.css";\nimport "./styles.css";\n');
  });

  it("preloads the display face from index.html", () => {
    expect(read("index.html")).toContain(
      '    <link rel="preload" href="/src/fonts/epilogue-latin.woff2" as="font" type="font/woff2" crossorigin />\n' +
        "    <title>",
    );
  });

  it("ships each font's licence with the site", () => {
    for (const [file, owner] of [
      ["OFL-Epilogue.txt", "The Epilogue Project Authors"],
      ["OFL-Inter.txt", "The Inter Project Authors"],
      ["OFL-IBM-Plex-Mono.txt", "IBM Corp."],
    ] as const) {
      const text = read(`public/licences/${file}`);
      expect(text).toContain(owner);
      expect(text).toContain("SIL Open Font License, Version 1.1");
    }
  });
});
