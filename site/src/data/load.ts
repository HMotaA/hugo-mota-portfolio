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

/** Bytes of a base64 string. */
export function base64ToBytes(b64: string): Uint8Array {
  const binary = atob(b64);
  const bytes = new Uint8Array(binary.length);
  for (let i = 0; i < binary.length; i++) {
    bytes[i] = binary.charCodeAt(i);
  }
  return bytes;
}

/** Throws unless doc is an object whose contract is site-data/v1. */
export function checkContract(name: string, doc: unknown): void {
  const contract = doc != null && typeof doc === "object" ? (doc as { contract?: unknown }).contract : undefined;
  if (contract !== CONTRACT) {
    throw new Error(`${name}.json: expected contract ${CONTRACT}, got ${String(contract)}`);
  }
}

/** Decodes the galaxy document: little-endian int16 positions and uint8 type and outcome arrays. */
export function decodeGalaxy(doc: GalaxyDoc): Galaxy {
  const raw = base64ToBytes(doc.positions);
  if (raw.length !== doc.n * 6) {
    throw new Error(`galaxy.json: positions hold ${raw.length} bytes, expected ${doc.n * 6}`);
  }
  const view = new DataView(raw.buffer, raw.byteOffset, raw.byteLength);
  const positions = new Int16Array(doc.n * 3);
  for (let i = 0; i < positions.length; i++) {
    positions[i] = view.getInt16(i * 2, true);
  }
  const typeId = base64ToBytes(doc.type_id);
  const saidYes = base64ToBytes(doc.said_yes);
  if (typeId.length !== doc.n || saidYes.length !== doc.n) {
    throw new Error(`galaxy.json: expected ${doc.n} types and outcomes, got ${typeId.length} and ${saidYes.length}`);
  }
  return { n: doc.n, positions, typeId, saidYes, scale: doc.scale, layout: doc.layout };
}

/** fetch() returning the parsed JSON; throws on an HTTP error. */
export const defaultFetch: FetchJson = async (url) => {
  const response = await fetch(url);
  if (!response.ok) {
    throw new Error(`${url}: HTTP ${response.status}`);
  }
  return response.json();
};

/** Fetches galaxy, types and meta from base (default /data/v1), checks their contract and decodes the galaxy. */
export async function loadSiteData(base = "/data/v1", fetchJson: FetchJson = defaultFetch): Promise<SiteData> {
  const [galaxy, types, meta] = await Promise.all(
    ["galaxy", "types", "meta"].map((name) => fetchJson(`${base}/${name}.json`)),
  );
  checkContract("galaxy", galaxy);
  checkContract("types", types);
  checkContract("meta", meta);
  return { galaxy: decodeGalaxy(galaxy as GalaxyDoc), types: types as TypesDoc, meta: meta as MetaDoc };
}
