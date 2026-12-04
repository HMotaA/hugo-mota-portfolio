/** The chosen persona type lives in the URL (?type=1 to ?type=10), so a chapter opened from a cold link keeps it. */
import { useCallback } from "react";
import { useSearchParams } from "react-router";

/** 1-10 for "1".."10" exactly (no signs, spaces, decimals or leading zeros); null for anything else or no value. */
export function parseTypeParam(value: string | null): number | null {
  if (value === null || !/^(?:[1-9]|10)$/.test(value)) {
    return null;
  }
  return Number(value);
}

/** The search string with ?type set to type (or removed when null), other parameters kept in order. */
export function withType(search: string, type: number | null): string {
  const params = new URLSearchParams(search);
  if (type === null) {
    params.delete("type");
  } else {
    params.set("type", String(type));
  }
  const text = params.toString();
  return text ? `?${text}` : "";
}

/** [the chosen type or null, a setter that writes it to the URL as a new history entry]. */
export function useSelectedType(): [number | null, (type: number | null) => void] {
  const [params, setParams] = useSearchParams();
  const selected = parseTypeParam(params.get("type"));
  const select = useCallback(
    (type: number | null) => setParams((current) => new URLSearchParams(withType(current.toString(), type))),
    [setParams],
  );
  return [selected, select];
}
