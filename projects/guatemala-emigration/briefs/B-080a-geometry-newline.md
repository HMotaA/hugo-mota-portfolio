# Brief B-080a: end `site/src/map/geometry.ts` with a newline (exact-code brief, one edit)

## Goal
`site/src/map/geometry.ts` must end with a single newline character after its last line, `}`. Change nothing else.
The tests in `site/tests/map-geometry.test.ts` must still pass. Do not edit any test.

## Files to read (only these; everything else you need is in this brief)
- `site/src/map/geometry.ts` (its last 5 lines are enough)
- **Do not read `docs/`, `data/`, `briefs/`, `reports/`, `site/public/`** or any other file.

## Context
B-080 wrote the file without a final newline; the brief's rules require one.

## The change
The diff:
```diff
diff --git a/site/src/map/geometry.ts b/site/src/map/geometry.ts
index 0da7e5f..178cdd8 100644
--- a/site/src/map/geometry.ts
+++ b/site/src/map/geometry.ts
@@ -81,4 +81,4 @@ export function lineWidth(count: number | null, max: number): number {
 export function bandFill(banda: number): string {
   if (!Number.isInteger(banda) || banda < 1 || banda > 5) throw new Error(`band ${banda} is not 1 to 5`);
   return `var(--data-seq-${banda})`;
-}
\ No newline at end of file
+}
```

Run exactly this command from the current folder, once:
`printf '\n' >> site/src/map/geometry.ts`

Reference ran: `npm --prefix site run check` (35 of 35 tests), 2026-12-19, with the file ending in a newline.

## Known pitfalls
- Add exactly one newline; the file must not end with a blank line.

## How to work
- Run commands from the current folder; don't `cd`. Keep your reasoning short. Never create any other file.

## Rules
- Only edit `site/src/map/geometry.ts`.
- Do not edit any test.
- Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `python3 -c "t = open('site/src/map/geometry.ts').read(); assert t.endswith('}\\n') and not t.endswith('\\n\\n')" && npm --prefix site run typecheck && npm --prefix site run lint && npm --prefix site run test -- tests/map-geometry.test.ts`
