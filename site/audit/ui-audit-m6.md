# ui-audit: chapter 6, Can we trust it? (M6), 2026-12-03

Built site served like Cloudflare Pages (`site/scripts/serve-dist.mjs`). Screen: chapter 6 (`/trust`) at 1,280 and
375 px in the browser pane.

**Verdict: pass**, after four fixes made during the build, before this audit:

1. A class clash: chapter 2's round `.fig` style turned the first chart's figure into a large empty circle (a gap under
   the chart). The chapter's figures are now `.tfig`.
2. "Closest overall" carried a Pass badge although it is not a pass/miss rule; it now carries a neutral "Result".
3. The type-by-type chart had no key for its three shapes, and the triangle hid behind the circle where the two systems
   agree. The circle is now hollow, and an HTML key sits under the chart.
4. On phones the charts shrank until their labels were about 6 px. They now keep a readable width and scroll inside
   their frame (each frame is focusable and labelled); the tables, which carry the same numbers, become one card per
   row.

| Check | Result |
|---|---|
| Palette (`palette_check.py`, `audit/pairs-m6.json` = M5's pairs + chapter 6's) | **Pass**, no raw colours. New graphic pairs on night: faint 5.35:1 (the "what really happened" line, the diagonal), dust 8.45:1 (ranges, the types' squares), star 16.78:1 (the algorithm's circles), accent 12.59:1 (with-types triangles, test-block points). Accepted texture with its reason: the "close enough" band and gridlines (grid on night, 1.33:1) |
| Identity never by colour alone | Each system has a shape (circle, square, triangle) and a direct label or key; the real rate per type is a tick in the type's colour, named in the key and in each hover title |
| Tables beside charts | The results table (every rule marked pass or miss) and the AI table carry every number; the calibration points have hover titles |
| No sideways scroll | 375 and 1,280 px: `scrollWidth` equals the window width (also an end-to-end test at 375 px) |
| Honesty | Pass, Miss or Result first on every rule line; the AI layer in its own section, never ranked; the limit sits beside the value; "looked at after 2010 was opened" on the AI table; the pre-registered combined score as one neutral line; the simulator named as untestable on 2010 |
| Console | No errors |
| axe | 0 serious or critical (end-to-end suite, `/trust`) |
| Lighthouse | `/trust`: accessibility 100, best practices 100, performance 97 phone and 100 desktop |

## Five-second and one-minute test (judge)

1. **Five seconds:** "A results page for a year the models never saw: the algorithm came close on the overall rate,
   missed on ranking."
2. **One minute:** "The algorithm got the 2010 level about right but not who or which types; the AI personas are a
   separate layer that gives reasons and flags cases worth a second look; they doubted 78% of its correct 'likely'
   calls and 71% of its wrong ones, so their doubts point to where to look, not to who is wrong." (Corrected in M6b:
   the first version claimed equal rates, which the numbers don't support.)
