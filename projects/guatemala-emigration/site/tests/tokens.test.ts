import { describe, expect, it } from "vitest";
import { tokens } from "../src/tokens";

// The values site/design/DESIGN.md sets (T-803); a regenerated tokens.ts that drifts from them fails here.
describe("design tokens (T-803)", () => {
  it("carries the Salidas accent and the five-band ramp in light mode", () => {
    expect(tokens.light.accent).toBe("#b85207");
    expect(tokens.light["on-accent"]).toBe(tokens.light.surface);
    const ramp = [1, 2, 3, 4, 5].map((i) => tokens.light[`data-seq-${i}` as keyof typeof tokens.light]);
    expect(ramp).toEqual(["#6e82b4", "#5664ac", "#43459d", "#332d7d", "#221b55"]);
    expect(Object.keys(tokens.light).filter((k) => k.startsWith("data-seq-"))).toHaveLength(5);
  });

  it("keeps the gap map's three classes apart from the ramp", () => {
    expect([tokens.light["data-div-1"], tokens.light["data-div-2"], tokens.light["data-div-3"]]).toEqual([
      "#0c6468",
      "#7e848a",
      "#4f4b9d",
    ]);
  });
});
