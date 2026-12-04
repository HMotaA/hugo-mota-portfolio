import { describe, expect, test } from "vitest";
import * as scene from "../src/galaxy/scene";
import { hasWebGL } from "../src/galaxy/webgl";

describe("galaxy scene module", () => {
  test("exports the scene factory and the fixed fly-in seed", () => {
    expect(typeof scene.createGalaxyScene).toBe("function");
    expect(scene.FLY_IN_SEED).toBe(20261202);
    expect(Object.keys(scene).sort()).toEqual(["FLY_IN_SEED", "createGalaxyScene"]);
  });

  test("hasWebGL is false without a WebGL context, and never throws", () => {
    expect(hasWebGL()).toBe(false);
    const broken = { createElement: () => { throw new Error("no canvas"); } } as unknown as Document;
    expect(hasWebGL(broken)).toBe(false);
    const fake = { createElement: () => ({ getContext: (kind: string) => (kind === "webgl" ? {} : null) }) } as unknown as Document;
    expect(hasWebGL(fake)).toBe(true);
  });
});
