# Brief B-025e: labels.ts, reuse the boxes instead of computing them twice (exact-code brief)

## Goal
In `site/src/galaxy/labels.ts`, the final `return` recomputes every label's position with the same formulas as
`typeBox` and `tickBox`. Keep the boxes you already computed and return them. Behaviour must not change: all tests,
including `site/tests/galaxy-labels.test.ts`, keep passing. **Do not edit any test.**

## Files to read
- `site/src/galaxy/labels.ts`
- **Do not open any other file.** Don't `cd`.

## The change (four small targeted edits with the edit tool; never rewrite the file)
1. Replace the line
   `  const typeVisible: boolean[] = new Array(types.length).fill(false);`
   with
   `  const typeSpots: LabelSpot[] = types.map(() => ({ left: 0, top: 0, visible: false }));`
2. In the type loop, replace `    typeVisible[i] = visible;` with
   `    typeSpots[i] = { left: box.left, top: box.top, visible };`
3. Do the same for ticks: replace
   `  const tickVisible: boolean[] = new Array(ticks.length).fill(false);` with
   `  const tickSpots: LabelSpot[] = ticks.map(() => ({ left: 0, top: 0, visible: false }));`
   and in the tick loop replace `    tickVisible[i] = visible;` with
   `    tickSpots[i] = { left: box.left, top: box.top, visible };`
4. Replace the whole final return block (from `  return {` to its closing `  };`) with:
   ```ts
  return { types: typeSpots, ticks: tickSpots };
   ```

## Rules
- Only this file. These must pass: `npm --prefix site run typecheck`, `npm --prefix site run lint`,
  `npm --prefix site run test`.
