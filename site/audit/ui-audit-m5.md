# ui-audit: chapter 3, the AI personas (M5), 2026-12-03

Built site served like Cloudflare Pages (`site/scripts/serve-dist.mjs`). Screen: chapter 3 (`/persona`), types 1, 9
and 10, at 1,440, 768 and 375 px in the browser pane, with the closed sections shut and open.

**Verdict: pass.** One layout fix during the build, before the audit: four cards in an auto-fit grid left one orphan
card at 1,440 px; the grid now holds two columns on wide screens and one below about 800 px.

| Check | Result |
|---|---|
| Palette (`palette_check.py`, `audit/pairs-m5.json` = M4's pairs + chapter 3's, tokens + `styles.css` in `audit/site-palette.css`) | **Pass**, no raw colours. New pairs: star on panel (text) 15.48:1; dust on panel (text) 7.80:1; accent on panel (the honest line's rule) 11.62:1. Accepted texture, with its reason in the pairs file: the answer outline (rule on panel, 1.64:1), which only groups an answer whose label and text are 4.5:1 or more |
| No sideways scroll | 375, 768 and 1,440 px: `scrollWidth` equals the window width (also an end-to-end test at 375 px) |
| Layout | 1,440 px: two columns of two cards; 768 and 375 px: one column. Nothing clips; the long persona label wraps inside its chip |
| Phone length | 375 px, type 10: about 6 screens with the sections closed (14,000 px with all twelve open). The moments and cards are closed by default, as the plan requires |
| Honesty | The honest line ("not the customers' own words… don't predict… 2010") sits above every answer, in an accent-ruled panel; every answer carries "✦ AI persona of customer #n, not their words"; the bank's facts carry "● Real"; card sentences carry their source; left-out answers say why, in place; the footer names the model, card, date and selection rule |
| One meaning per mark | No marks or animation on this chapter |
| Reduced motion | Nothing moves |
| Keyboard | The type picker is a select; the closed sections are native `details`, opened with Enter or Space; focus stays visible (the site's `:focus-visible` ring) |
| Console | No errors |
| axe | 0 serious or critical (end-to-end suite, `/persona`) |
| Lighthouse | `/persona`: accessibility 100, performance 100, best practices 100, phone and desktop |

## Five-second and one-minute test (judge)

1. **Five seconds:** "Four bank customers and what an AI pretending to be each of them said about a savings call; it
   says up front these aren't real people's words."
2. **One minute:** "The algorithm gives each customer a percentage, but the AI personas give reasons, mostly cash
   before payday and not wanting to lock money away, and they don't predict who says yes."

Both match the plan's intent (understanding, not prediction).
