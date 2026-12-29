// Loads the scroll map's four files (M8, B-083; gap map B-091): the topology, the board, the year rail and the gap
// map, with the UI plan's states.
import { useCallback, useEffect, useState } from "react";
import type { Board, Gap, Years } from "../data/types";
import { type MapShapes, parseTopology } from "./geometry";

export interface MapData {
  shapes: MapShapes;
  board: Board;
  years: Years;
  gap: Gap;
}

export type LoadState =
  | { status: "loading" }
  | { status: "ready"; data: MapData }
  | { status: "empty" }
  | { status: "error"; message: string };

export const DATA_PATHS = {
  topo: "geo/muni2002.topo.json",
  board: "data/tablero.json",
  years: "data/anios.json",
  gap: "data/brecha.json",
};
const NOT_FOUND = 404;

type Fetcher = (url: string) => Promise<Response>;
// One function for the life of the page: a new one each render would re-run the effect and fetch again.
const defaultFetch: Fetcher = (url) => fetch(url);

/** The four files from `base`; null when any is missing (404); throws on any other failure or bad JSON. */
export async function loadMapData(base: string, fetcher: Fetcher): Promise<MapData | null> {
  const urls = [DATA_PATHS.topo, DATA_PATHS.board, DATA_PATHS.years, DATA_PATHS.gap].map((p) => `${base}${p}`);
  const responses = await Promise.all(urls.map((u) => fetcher(u)));
  if (responses.some((r) => r.status === NOT_FOUND)) return null;
  const bad = responses.find((r) => !r.ok);
  if (bad) throw new Error(`map data request failed with status ${bad.status}`);
  const [topo, board, years, gap] = (await Promise.all(responses.map((r) => r.json()))) as [unknown, Board, Years, Gap];
  return { shapes: parseTopology(topo), board, years, gap };
}

/** The map data's load state, a retry that loads again from the start, and whether it has been retried. */
export function useMapData(
  base: string,
  fetcher: Fetcher = defaultFetch,
): { state: LoadState; retry: () => void; retried: boolean } {
  const [state, setState] = useState<LoadState>({ status: "loading" });
  const [attempt, setAttempt] = useState(0);
  useEffect(() => {
    let live = true;
    loadMapData(base, fetcher).then(
      (data) => {
        if (live) setState(data ? { status: "ready", data } : { status: "empty" });
      },
      (e: unknown) => {
        if (live) setState({ status: "error", message: e instanceof Error ? e.message : String(e) });
      },
    );
    return () => {
      live = false;
    };
  }, [base, fetcher, attempt]);
  const retry = useCallback(() => {
    setState({ status: "loading" });
    setAttempt((a) => a + 1);
  }, []);
  return { state, retry, retried: attempt > 0 };
}
