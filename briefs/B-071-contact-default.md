# Brief B-071: whom to contact starts at a ratio that shows a real split (exact-code brief; from the seventh story audit)

## Goal
A cold reader found "whom to contact" said nothing at its default: at a value-to-cost ratio of 20, every type is
"Contact, Robust", because every type's break-even ratio is between 3 and 16. Starting at 10 shows a real split (three
types worth contacting, seven not). Apply exactly the diff below. The tests in `site/tests/builder.test.tsx` must pass,
and all other tests keep passing. **Do not edit any test.**

## Files to read (only these)
- `site/src/chapters/WhomToContact.tsx`, only to apply the edit. **Do not open any other file.** Don't `cd`.

## Apply exactly this diff; change nothing else
```diff
diff --git a/site/src/chapters/WhomToContact.tsx b/site/src/chapters/WhomToContact.tsx
index 2774116..c220691 100644
--- a/site/src/chapters/WhomToContact.tsx
+++ b/site/src/chapters/WhomToContact.tsx
@@ -6,7 +6,8 @@ import type { EngineDoc } from "../data/schema-types";
 import { decide, positionOf, ratioAt } from "../engine/decisionB";
 
 const WORDS = story.contact;
-const DEFAULT_RATIO = 20;
+/** 10: inside the types' break-even range (3 to 16), so the default shows a real split; 20 would contact everyone. */
+const DEFAULT_RATIO = 10;
 
 export function WhomToContact({ block, names }: { block: EngineDoc["decision_b"]; names: Record<number, string> }) {
   const [position, setPosition] = useState(positionOf(DEFAULT_RATIO));
```

## Rules
- Only this file; one edit.
- **After your edit, run all of these again and stop only when that final run passes:**
  `npm --prefix site run typecheck`, `npm --prefix site run lint`, `npm --prefix site run test`.
