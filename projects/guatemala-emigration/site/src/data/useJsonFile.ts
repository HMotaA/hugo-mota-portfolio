// Loads one site data file with the UI plan's states (M8, B-094): loading, ready, empty (the file is missing) and
// error, with a retry. The board, the manifest and the desk each read one file through it.
import { useCallback, useEffect, useState } from "react";

export type FileState<T> =
  | { status: "loading" }
  | { status: "ready"; data: T }
  | { status: "empty" }
  | { status: "error"; message: string };

export type Fetcher = (url: string) => Promise<Response>;

const NOT_FOUND = 404;
// One function for the life of the page: a new one each render would re-run the effect and fetch again.
const defaultFetch: Fetcher = (url) => fetch(url);

/** The parsed JSON at `base + path`; null when the file is missing (404); throws on another failure or bad JSON. */
export async function loadJsonFile<T>(base: string, path: string, fetcher: Fetcher): Promise<T | null> {
  const response = await fetcher(`${base}${path}`);
  if (response.status === NOT_FOUND) return null;
  if (!response.ok) throw new Error(`${path} request failed with status ${response.status}`);
  return (await response.json()) as T;
}

/** The file's load state, a retry that loads it again from the start, and whether it has been retried. */
export function useJsonFile<T>(
  base: string,
  path: string,
  fetcher: Fetcher = defaultFetch,
): { state: FileState<T>; retry: () => void; retried: boolean } {
  const [state, setState] = useState<FileState<T>>({ status: "loading" });
  const [attempt, setAttempt] = useState(0);
  useEffect(() => {
    let live = true;
    loadJsonFile<T>(base, path, fetcher).then(
      (data) => {
        if (live) setState(data === null ? { status: "empty" } : { status: "ready", data });
      },
      (e: unknown) => {
        if (live) setState({ status: "error", message: e instanceof Error ? e.message : String(e) });
      },
    );
    return () => {
      live = false;
    };
  }, [base, path, fetcher, attempt]);
  const retry = useCallback(() => {
    setState({ status: "loading" });
    setAttempt((a) => a + 1);
  }, []);
  return { state, retry, retried: attempt > 0 };
}
