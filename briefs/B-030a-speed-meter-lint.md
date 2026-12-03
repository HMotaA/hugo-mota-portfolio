# Brief B-030a: speed meter, lint fix (exact-code brief; retry of B-030)

## Goal
Apply B-030 again, as before, then fix the two lint errors it left. The B-030 brief is
`briefs/B-030-speed-meter-and-icon.md`: read it and do everything it says.

**One rule changes:** in `fpsFrom`, never use the non-null assertion `!` (the lint rule
`@typescript-eslint/no-non-null-assertion` forbids it). Write the two lines exactly like this:
```ts
  const first = timestamps[0] ?? 0;
  const last = timestamps[timestamps.length - 1] ?? first;
```

## Files to read
- `briefs/B-030-speed-meter-and-icon.md` and the files it lists. Nothing else. Don't `cd`.

## Rules
- After your **last** edit, run all four checks again, in this order, and only stop when all four pass in that final
  run: `npm --prefix site run typecheck`, `npm --prefix site run lint`, `npm --prefix site run test`,
  `npm --prefix site run build`. (In B-030 you fixed a lint error and then didn't run lint again.)
