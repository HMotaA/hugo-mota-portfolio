# Brief B-023a: typed loaders for the site data (spec brief, TypeScript)

## Goal
Create `site/src/data/load.ts` with the types and five functions below. The tests in `site/tests/load.test.ts` must
pass. **Do not edit any test**, and do not edit `site/src/data/schema-types.ts` (it is generated from the schemas).

## Files to read (only these)
- `site/tests/load.test.ts`
- `site/src/data/schema-types.ts` (read only: the generated types `GalaxyDoc`, `TypesDoc`, `MetaDoc`)
- **Do not open any other file**, and in particular not the JSON files in `site/public/data/` (one is 335 KB on one
  line). Don't `cd`. Don't run `npm install`.

## Context
The site loads three JSON files from `/data/v1/`: `galaxy.json`, `types.json`, `meta.json`. The export and CI already
validate them against JSON Schemas, so the browser only checks the contract header (`"contract": "site-data/v1"`) and
array lengths. The galaxy packs its arrays as base64: `positions` holds little-endian int16 values (x, y, z per point,
so `n * 3` values, `n * 6` bytes); `type_id` and `said_yes` hold one byte per point.

## The file (write exactly these exports, with no extra conditions or helpers)
```ts
/** Loads the site data (site-data/v1) and decodes the galaxy's packed arrays. Validation is done by the export and
 * CI against the JSON Schemas; here only the contract header and the array lengths are checked. */
import type { GalaxyDoc, MetaDoc, TypesDoc } from "./schema-types";

export const CONTRACT = "site-data/v1";

export interface Galaxy {
  n: number;
  /** n x 3 quantised coordinates (x, y, z), 0..q_max. */
  positions: Int16Array;
  /** n values 1..10. */
  typeId: Uint8Array;
  /** n values 0 or 1. */
  saidYes: Uint8Array;
  scale: GalaxyDoc["scale"];
  layout: GalaxyDoc["layout"];
}

export interface SiteData {
  galaxy: Galaxy;
  types: TypesDoc;
  meta: MetaDoc;
}

export type FetchJson = (url: string) => Promise<unknown>;
```

Functions (exact signatures and steps):
```ts
/** Bytes of a base64 string. */
export function base64ToBytes(b64: string): Uint8Array
//   binary = atob(b64); bytes = new Uint8Array(binary.length); bytes[i] = binary.charCodeAt(i) for each i; return bytes

/** Throws unless doc is an object whose contract is site-data/v1. */
export function checkContract(name: string, doc: unknown): void
//   contract = (doc is a non-null object) ? (doc as { contract?: unknown }).contract : undefined
//   if contract !== CONTRACT: throw new Error(`${name}.json: expected contract ${CONTRACT}, got ${String(contract)}`)

/** Decodes the galaxy document: little-endian int16 positions and uint8 type and outcome arrays. */
export function decodeGalaxy(doc: GalaxyDoc): Galaxy
//   raw = base64ToBytes(doc.positions)
//   if raw.length !== doc.n * 6: throw new Error(`galaxy.json: positions hold ${raw.length} bytes, expected ${doc.n * 6}`)
//   view = new DataView(raw.buffer, raw.byteOffset, raw.byteLength)
//   positions = new Int16Array(doc.n * 3); positions[i] = view.getInt16(i * 2, true) for each i   <- true = little-endian
//   typeId = base64ToBytes(doc.type_id); saidYes = base64ToBytes(doc.said_yes)
//   if typeId.length !== doc.n || saidYes.length !== doc.n:
//     throw new Error(`galaxy.json: expected ${doc.n} types and outcomes, got ${typeId.length} and ${saidYes.length}`)
//   return { n: doc.n, positions, typeId, saidYes, scale: doc.scale, layout: doc.layout }

// Not exported:
const defaultFetch: FetchJson = async (url) => {
//   response = await fetch(url); if !response.ok: throw new Error(`${url}: HTTP ${response.status}`); return response.json()
};

/** Fetches galaxy, types and meta from base (default /data/v1), checks their contract and decodes the galaxy. */
export async function loadSiteData(base = "/data/v1", fetchJson: FetchJson = defaultFetch): Promise<SiteData>
//   [galaxy, types, meta] = await Promise.all(["galaxy", "types", "meta"].map((name) => fetchJson(`${base}/${name}.json`)))
//   checkContract("galaxy", galaxy); checkContract("types", types); checkContract("meta", meta)
//   return { galaxy: decodeGalaxy(galaxy as GalaxyDoc), types: types as TypesDoc, meta: meta as MetaDoc }
```

## Known pitfalls
- `new Int16Array(raw.buffer)` would use the machine's byte order and fail on odd offsets: use the `DataView` loop.
- Keep `import type` (the project uses `verbatimModuleSyntax`).
- The error messages are checked by the tests: copy them exactly.

## How to work
- Create the file with the write tool; run commands from the current folder; don't `cd`.
- If a check fails, fix your own file with small targeted edits; never rewrite it whole.

## Rules
- Only create `site/src/data/load.ts`. No new dependencies. No colour literals, no `console` calls.
- These must pass: `npm --prefix site run typecheck`, `npm --prefix site run lint`, `npm --prefix site run test`.
