# Brief B-035a: fix decisionValues (exact-code brief; retry of B-035)

## Goal
`decisionValues` in `site/src/engine/acceptance.ts` gives wrong option indices: the lines
`rest %= sr;` and `rest = Math.floor(rest / sr);` leave `rest` at 0, so every index after the rate is wrong. A new
test in `site/tests/engine-acceptance.test.ts` (brute force over all levers) now catches it. **Do not edit any test.**

## Files to read
- `site/src/engine/acceptance.ts` (only this file). Don't `cd`.

## The change
Replace the **whole body** of `decisionValues` (keep its signature and its doc comment) with exactly this, using one
targeted edit:
```ts
  const sizes = [d.C, d.tau, d.k, d.l, d.r];
  const options = sizes[axis] ?? 1;
  const per = d.C * offerCount(d);
  const values = new Float64Array(d.n * d.T * options).fill(-Infinity);
  for (let st = 0; st < d.n * d.T; st++) {
    for (let j = 0; j < per; j++) {
      let rest = j;
      const idx = [0, 0, 0, 0, 0];
      for (let a = 4; a >= 0; a--) {
        const size = sizes[a] ?? 1;
        idx[a] = rest % size;
        rest = Math.floor(rest / size);
      }
      const v = A[st * per + j] ?? -Infinity;
      const at = st * options + (idx[axis] ?? 0);
      if (v > (values[at] ?? -Infinity)) values[at] = v;
    }
  }
  return { values, options };
```
Change nothing else in the file.

## Rules
- **After your last edit, run all of these again and stop only when that final run passes:**
  `npm --prefix site run typecheck`, `npm --prefix site run lint`, `npm --prefix site run test`.
