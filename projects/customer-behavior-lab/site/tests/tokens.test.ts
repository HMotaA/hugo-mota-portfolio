import { expect, test } from "vitest";
import { color, linear, typeColor, typeDim } from "../src/tokens";

test("ten type colours and ten dim steps, in type order", () => {
  expect(typeColor).toHaveLength(10);
  expect(typeDim).toHaveLength(10);
  expect(typeColor[0]).toBe(color["type-1"]);
  expect(typeColor[5]).toBe("#fdcbe9");
  expect(typeDim[9]).toBe(color["type-10-dim"]);
});

test("every colour is a hex string with a linear twin in [0, 1]", () => {
  for (const [name, value] of Object.entries(color)) {
    expect(value).toMatch(/^#[0-9a-f]{6}([0-9a-f]{2})?$/);
    const lin = linear[name as keyof typeof linear];
    expect(lin).toHaveLength(4);
    for (const channel of lin) {
      expect(channel).toBeGreaterThanOrEqual(0);
      expect(channel).toBeLessThanOrEqual(1);
    }
  }
});

test("the accent is the one gold and no type uses it", () => {
  expect(color.accent).toBe("#f8ca65");
  expect(typeColor).not.toContain(color.accent);
});
