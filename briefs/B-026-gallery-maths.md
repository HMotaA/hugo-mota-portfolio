# Brief B-026: gallery maths for chapter 2 (spec brief, TypeScript)

## Goal
Create `site/src/chapters/gallery.ts` with the three functions below. The tests in `site/tests/gallery.test.ts` must
pass, and all other tests keep passing. **Do not edit any test.**

## Files to read (only these)
- `site/tests/gallery.test.ts`
- **Do not open any other file.** From `../data/schema-types` you need two types:
  `TypesDoc["types"][number]` (one persona type: `type_id`, `name`, `size`, `yes_rate`, `customers`) and `Customer`
  (`customer_id`, `galaxy_index`, `real: { said_yes: boolean }`). Import them with `import type`.
  Don't `cd`. Don't run `npm install`.

## Context
Chapter 2 shows the ten types as cards, each with 100 real customers drawn as figures, a filled figure for each who
said yes. The cards run from the least likely type to say yes to the most likely, and the headline says how many
times more often the top type says yes than the bottom one.

## Functions (exact signatures; write exactly these rules, with no extra conditions)
Start the file with this comment:
`/** Gallery maths for chapter 2: the order of the ten cards, the 100 figures of each, and the headline ratio. */`

```ts
type TypeEntry = TypesDoc["types"][number];   // not exported

/** Cards from the lowest yes-rate to the highest; ties keep type order. */
export function galleryOrder(types: readonly TypeEntry[]): TypeEntry[]
// A new array (never sort the argument in place), sorted by yes_rate ascending, then type_id ascending.

/** The 100 figures in reading order: those who said yes first (filled), then the rest; each group in customer order. */
export function figures(customers: readonly Customer[]): Customer[]
// A new array: every customer with real.said_yes true, in the order given, then every other customer, in the order given.

/** How many times more often the most likely type says yes than the least likely, rounded to a whole number. */
export function timesAsOften(types: readonly TypeEntry[]): number
// Math.round(highest yes_rate / lowest yes_rate)
```

## How to work
- Create the file with the write tool; run commands from the current folder; don't `cd`.
- If a check fails, fix your own file with small targeted edits; never rewrite it whole.

## Rules
- Only create `site/src/chapters/gallery.ts`. No new dependencies. No colour literals, no `console`.
- These must pass: `npm --prefix site run typecheck`, `npm --prefix site run lint`, `npm --prefix site run test`.
