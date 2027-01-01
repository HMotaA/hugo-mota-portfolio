// Tests for site/src/data/shapes.ts (2027-01-01): every field of every data file, taken away in turn, is missed.
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { describe, expect, it } from "vitest";
import { BOARD_SHAPE, DESK_SHAPE, FINDINGS_SHAPE, GAP_SHAPE, MANIFEST_SHAPE, misfit, requireShape, type Shape, YEARS_SHAPE } from "../src/data/shapes";

const load = (name: string): unknown => JSON.parse(readFileSync(resolve(process.cwd(), `public/data/${name}.json`), "utf8"));

/** Every path to a field that the shape asks for, through the first item of each list. */
function paths(shape: Shape): string[][] {
  if (typeof shape === "string") return [];
  if (Array.isArray(shape)) return paths(shape[0]).map((p) => ["0", ...p]);
  return Object.entries(shape).flatMap(([k, s]) => [[k], ...paths(s).map((p) => [k, ...p])]);
}

function without(file: unknown, path: string[]): unknown {
  const copy = structuredClone(file) as Record<string, unknown>;
  const last = path.at(-1) as string;
  const holder = path.slice(0, -1).reduce<Record<string, unknown>>((o, k) => o[k] as Record<string, unknown>, copy);
  expect(holder).toHaveProperty(last);
  Reflect.deleteProperty(holder, last);
  return copy;
}

describe.each([
  ["tablero", BOARD_SHAPE, 14],
  ["anios", YEARS_SHAPE, 5],
  ["brecha", GAP_SHAPE, 11],
  ["manifiesto", MANIFEST_SHAPE, 10],
  ["mesa", DESK_SHAPE, 23],
  ["hallazgos", FINDINGS_SHAPE, 48],
] as const)("%s.json", (name, shape, fields) => {
  it("is as its shape says", () => {
    expect(misfit(load(name), shape)).toBeNull();
  });
  it("is refused without any one of its fields, and when it is null", () => {
    const all = paths(shape);
    expect(all).toHaveLength(fields);
    for (const path of all) expect(misfit(without(load(name), path), shape)).toBe(path.join("."));
    expect(misfit(null, shape)).toBe("the file");
  });
});

it("tells an allowed null from a missing value, and a short interval from a whole one", () => {
  expect(misfit([1, null], ["number?"])).toBeNull();
  expect(misfit({}, { a: "number?" })).toBe("a");
  expect(misfit([1], ["number", 2])).toBe("the file");
  expect(() => requireShape({ a: "1" }, { a: "number" })).toThrow("at a");
  expect(() => requireShape({ a: 1, b: 2 }, { a: "number" })).not.toThrow();
});
