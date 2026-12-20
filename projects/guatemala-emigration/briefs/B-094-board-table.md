# Brief B-094: the departures board table and a one-file loader (exact-code brief, two new files)

## Goal
Create `site/src/data/useJsonFile.ts` and `site/src/board/DepartureBoard.tsx` exactly as below. The tests in
`site/tests/json-file.test.tsx` and `site/tests/board.test.tsx` must pass. Do not edit any test.

## Files to read (only these; everything else you need is in this brief)
- None. Both files are new and their full text is below.
- **Do not read `docs/`, `data/`, `briefs/`, `reports/`, `site/public/`, `site/design/`, `site/tests/`,
  `site/e2e/`** or any other file. The `Board`, `BoardRow` and `Estado` types are in `site/src/data/types.ts`: written
  and tested; do not open or change it. Never install anything.

## Context
M8, the first screen. The departures board lists the 22 departments by the share of households with someone abroad
in 2018, highest first. `useJsonFile` loads one site data file with the loading, ready, empty and error states; the
next brief puts the board and its states on the page.

## The new files (create each file with exactly the lines after the `+`)
```diff
diff --git a/site/src/board/DepartureBoard.tsx b/site/src/board/DepartureBoard.tsx
new file mode 100644
index 0000000..8a72ee6
--- /dev/null
+++ b/site/src/board/DepartureBoard.tsx
@@ -0,0 +1,59 @@
+// The departures board (M8, B-094): the 22 departments as rows of a flap board, highest share first, from
+// data/tablero.json. Every number is read from the file; the rows only sort and format it.
+import type { Board, BoardRow, Estado } from "../data/types";
+
+export const STATUS_WORDS: Record<Estado, string> = { above: "Above", near: "Near", below: "Below" };
+// Each row settles this long after the one above it (the flip itself is in board.css).
+export const ROW_DELAY_MS = 40;
+
+const N = new Intl.NumberFormat("en-US");
+const P = new Intl.NumberFormat("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
+
+/** The rate as the board prints it, with two decimals: 11.28 gives "11.28%". */
+export function formatRate(porcentaje: number): string {
+  return `${P.format(porcentaje)}%`;
+}
+
+/** The departments by share, highest first, ties by name; a new array, the board is not changed. */
+export function boardRows(board: Board): BoardRow[] {
+  return [...board.departamentos].sort((a, b) => b.porcentaje - a.porcentaje || a.nombre.localeCompare(b.nombre, "es"));
+}
+
+/** The line under the board: the national rate with its base, what "near" means and why it is a lower bound. */
+export function nationalLine(board: Board): string {
+  const n = board.nacional;
+  return (
+    `National rate: ${formatRate(n.porcentaje)} of households (${N.format(n.hogares_emigrante)} of ` +
+    `${N.format(n.hogares)}). Near means within ${N.format(board.cerca_puntos)} percentage point of it. ` +
+    "A lower bound: households that left whole are not counted."
+  );
+}
+
+/** The board as a table: department, share, households with someone abroad and status, one row per department. */
+export function DepartureBoard({ board }: { board: Board }) {
+  return (
+    <table className="board">
+      <caption>Departures: households with someone abroad in 2018, by department</caption>
+      <thead>
+        <tr>
+          <th scope="col">Department</th>
+          <th scope="col">Households (%)</th>
+          <th scope="col" className="board-count">
+            With someone abroad in 2018
+          </th>
+          <th scope="col">Status</th>
+        </tr>
+      </thead>
+      <tbody>
+        {boardRows(board).map((r, i) => (
+          <tr key={r.id} className="board-row" style={{ animationDelay: `${i * ROW_DELAY_MS}ms` }}>
+            <th scope="row">{r.nombre}</th>
+            <td>{formatRate(r.porcentaje)}</td>
+            <td className="board-count">{N.format(r.hogares_emigrante)} households</td>
+            <td>{STATUS_WORDS[r.estado]}</td>
+          </tr>
+        ))}
+      </tbody>
+    </table>
+  );
+}
diff --git a/site/src/data/useJsonFile.ts b/site/src/data/useJsonFile.ts
new file mode 100644
index 0000000..17c7938
--- /dev/null
+++ b/site/src/data/useJsonFile.ts
@@ -0,0 +1,52 @@
+// Loads one site data file with the UI plan's states (M8, B-094): loading, ready, empty (the file is missing) and
+// error, with a retry. The board, the manifest and the desk each read one file through it.
+import { useCallback, useEffect, useState } from "react";
+
+export type FileState<T> =
+  | { status: "loading" }
+  | { status: "ready"; data: T }
+  | { status: "empty" }
+  | { status: "error"; message: string };
+
+export type Fetcher = (url: string) => Promise<Response>;
+
+const NOT_FOUND = 404;
+// One function for the life of the page: a new one each render would re-run the effect and fetch again.
+const defaultFetch: Fetcher = (url) => fetch(url);
+
+/** The parsed JSON at `base + path`; null when the file is missing (404); throws on another failure or bad JSON. */
+export async function loadJsonFile<T>(base: string, path: string, fetcher: Fetcher): Promise<T | null> {
+  const response = await fetcher(`${base}${path}`);
+  if (response.status === NOT_FOUND) return null;
+  if (!response.ok) throw new Error(`${path} request failed with status ${response.status}`);
+  return (await response.json()) as T;
+}
+
+/** The file's load state and a retry that loads it again from the start. */
+export function useJsonFile<T>(
+  base: string,
+  path: string,
+  fetcher: Fetcher = defaultFetch,
+): { state: FileState<T>; retry: () => void } {
+  const [state, setState] = useState<FileState<T>>({ status: "loading" });
+  const [attempt, setAttempt] = useState(0);
+  useEffect(() => {
+    let live = true;
+    loadJsonFile<T>(base, path, fetcher).then(
+      (data) => {
+        if (live) setState(data === null ? { status: "empty" } : { status: "ready", data });
+      },
+      (e: unknown) => {
+        if (live) setState({ status: "error", message: e instanceof Error ? e.message : String(e) });
+      },
+    );
+    return () => {
+      live = false;
+    };
+  }, [base, path, fetcher, attempt]);
+  const retry = useCallback(() => {
+    setState({ status: "loading" });
+    setAttempt((a) => a + 1);
+  }, []);
+  return { state, retry };
+}
```

Reference ran: `npm --prefix site run check` (105 of 105 tests, build) and `npm --prefix site run e2e` (13 of 13),
2026-12-20.

## Known pitfalls
- Create the folder `site/src/board/` for the new board file.
- Copy every line exactly, comments included; keep each file's final newline.
- `animationDelay` is a style property in camel case; there is no CSS file in this brief.

## How to work
- Create each file with the file-writing tool, then fix any failure with small targeted edits. Run commands from the
  current folder; don't `cd`.
- Never run `npm install`, `npm ci` or the Playwright suite. Never create a test or probe file anywhere.

## Rules
- Only create `site/src/data/useJsonFile.ts` and `site/src/board/DepartureBoard.tsx`.
- Do not edit any test.
- Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `npm --prefix site run typecheck && npm --prefix site run lint && npm --prefix site run test -- tests/json-file.test.tsx tests/board.test.tsx`
