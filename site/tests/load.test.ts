import { describe, expect, test } from "vitest";
import galaxyJson from "../public/data/v1/galaxy.json";
import metaJson from "../public/data/v1/meta.json";
import typesJson from "../public/data/v1/types.json";
import { base64ToBytes, checkContract, CONTRACT, decodeGalaxy, loadSiteData } from "../src/data/load";
import type { GalaxyDoc } from "../src/data/schema-types";

const galaxyDoc = galaxyJson as GalaxyDoc;

describe("base64ToBytes", () => {
  test("decodes bytes, including high values", () => {
    expect(Array.from(base64ToBytes("AAH/gA=="))).toEqual([0, 1, 255, 128]);
    expect(base64ToBytes("")).toHaveLength(0);
  });
});

describe("checkContract", () => {
  test("accepts site-data/v1 and names the file otherwise", () => {
    expect(() => checkContract("types", { contract: CONTRACT })).not.toThrow();
    expect(() => checkContract("types", { contract: "site-data/v2" })).toThrow(/types\.json.*site-data\/v2/);
    expect(() => checkContract("meta", null)).toThrow(/meta\.json/);
    expect(() => checkContract("meta", "site-data/v1")).toThrow(/meta\.json/);
  });
});

describe("decodeGalaxy on the real data", () => {
  const g = decodeGalaxy(galaxyDoc);

  test("has 31,294 points with three coordinates each", () => {
    expect(g.n).toBe(31294);
    expect(g.positions).toBeInstanceOf(Int16Array);
    expect(g.positions).toHaveLength(31294 * 3);
    expect(g.typeId).toHaveLength(31294);
    expect(g.saidYes).toHaveLength(31294);
  });

  test("matches the Python export value for value (little-endian int16)", () => {
    expect(Array.from(g.positions.slice(0, 3))).toEqual([9375, 1091, 3700]);
    expect(Array.from(g.positions.slice(-3))).toEqual([5968, 5447, 372]);
    expect(g.positions.reduce((sum, v) => sum + v, 0)).toBe(362927868);
    expect(Math.min(...g.positions)).toBe(0);
    expect(Math.max(...g.positions)).toBe(9999);
  });

  test("types 1-10 with the real sizes, and 2,853 real yeses", () => {
    const counts = new Array<number>(11).fill(0);
    for (const t of g.typeId) counts[t] = (counts[t] ?? 0) + 1;
    expect(counts).toEqual([0, 3517, 5153, 4986, 3193, 731, 4977, 5499, 1596, 1025, 617]);
    expect(g.saidYes.reduce((sum, v) => sum + v, 0)).toBe(2853);
    expect(g.typeId[0]).toBe(1);
    expect(g.typeId[31293]).toBe(10);
  });

  test("keeps scale and layout as given", () => {
    expect(g.scale).toEqual(galaxyDoc.scale);
    expect(g.layout).toEqual(galaxyDoc.layout);
  });
});

describe("decodeGalaxy refuses broken arrays", () => {
  test("too few position bytes", () => {
    expect(() => decodeGalaxy({ ...galaxyDoc, positions: "AAAA" })).toThrow(/positions hold 3 bytes, expected 187764/);
  });
  test("too few types or outcomes", () => {
    expect(() => decodeGalaxy({ ...galaxyDoc, type_id: "AQI=" })).toThrow(/31294 types and outcomes, got 2/);
    expect(() => decodeGalaxy({ ...galaxyDoc, said_yes: "AA==" })).toThrow(/got 31294 and 1/);
  });
});

describe("loadSiteData", () => {
  const files: Record<string, unknown> = { galaxy: galaxyJson, types: typesJson, meta: metaJson };

  test("fetches the three files from the base path and decodes the galaxy", async () => {
    const asked: string[] = [];
    const data = await loadSiteData("/base", async (url) => {
      asked.push(url);
      return files[url.replace("/base/", "").replace(".json", "")];
    });
    expect(asked.sort()).toEqual(["/base/galaxy.json", "/base/meta.json", "/base/types.json"]);
    expect(data.galaxy.positions).toHaveLength(31294 * 3);
    expect(data.types.types).toHaveLength(10);
    expect(data.meta.datasets.types.file).toBe("types.json");
  });

  test("defaults to /data/v1", async () => {
    const asked: string[] = [];
    await loadSiteData(undefined, async (url) => {
      asked.push(url);
      return files[url.replace("/data/v1/", "").replace(".json", "")];
    });
    expect(asked).toContain("/data/v1/galaxy.json");
  });

  test("rejects a file with the wrong contract", async () => {
    const fetchJson = async (url: string) =>
      url.endsWith("meta.json") ? { contract: "site-data/v0" } : files[url.replace("/data/v1/", "").replace(".json", "")];
    await expect(loadSiteData(undefined, fetchJson)).rejects.toThrow(/meta\.json/);
  });
});
