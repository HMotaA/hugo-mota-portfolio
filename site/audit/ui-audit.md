# ui-audit: production site, chapters 1–2 (M3), 2026-12-02

Built site served like Cloudflare Pages (`site/scripts/serve-dist.mjs`). Screens: chapter 1 (galaxy), chapter 2
(gallery), one placeholder chapter. Widths 1,440, 768 and 375 px; reduced motion on for the screenshots.

| Check | Result |
|---|---|
| Palette (`palette_check.py`, `audit/pairs-site.json`, tokens + `styles.css`) | **Pass**: 52 pairs, 104 checks; no raw colours. Dim "did not say yes" steps are texture with a written reason (never the only cue) |
| Viewport tag | Present (`index.html`) |
| No horizontal page scroll | **Pass** at 1,440, 768 and 375 px (`scrollWidth === innerWidth`) |
| Labels don't collide or clip | **Failed on the first pass, fixed** (B-025d/e): three labels stacked at 1,440 px, one under the heading; labels cut at the right edge at 375 px. Now an end-to-end test checks inside-canvas, apart and off-text at all three widths |
| Text over the canvas | **Fixed**: the opening paragraph got a soft night halo; labels avoid each text block |
| Signature moment | Drag with momentum, type focus by label, list or URL; picking travels between chapters |
| Reduced motion | **Pass**: end state at once, no spin, labels still (end-to-end test) |
| Console | No errors |
| Honesty | Real badge on chapters 1 and 2; the sampling rule printed under the gallery; placeholders say when each chapter arrives |
| axe | **Pass**: 0 serious or critical on all seven routes (CI) |
| Keyboard | Skip link, chapter bar, type list and gallery buttons; galaxy labels are pointer shortcuts (`aria-hidden`), the list is the keyboard path |
| Lighthouse | Not run (no Lighthouse in this setup); M7 |

## Five-second and memorability

| Screen | After five seconds | The sentence they keep |
|---|---|---|
| Chapter 1 | "A galaxy of bank customers in ten coloured groups" | "Some groups float higher: they say yes more often" |
| Chapter 2 | "Ten groups, each as 100 dots, some filled" | "The best group says yes ten times as often as the worst" |

## Open

- Real frame rates on a named laptop and phone (`reports/m3/perf.md`): not measured yet (the browser pane was hidden,
  which throttles animation).
- The preview link waits for the Cloudflare account.
