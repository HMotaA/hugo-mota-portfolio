# ui-audit: the offer builder, whom to contact, the calls and the refusals (M5b), 2026-12-03

Built site served like Cloudflare Pages. Screens: chapter 5 (switches below the chart, whom to contact), chapter 4
(switches, why they refuse), chapter 3 (the call switch), at 1,280 px in the browser pane; 375 px through the
end-to-end suite's sideways-scroll check on `/persona`, `/why`, `/try`, `/trust` and `/built`.

**Verdict: pass**, after one fix found by the end-to-end suite during the build: on chapter 5 the switches (then above
the chart) and a longer lede pushed the 200 futures below the fold, so the wave never started on load. The switches
now sit under the verdict and the lede is shorter; the chart's top is at 594 px of a 720 px window, enough for its
start rule (35% visible). This margin is tight and is listed for M7's design review.

| Check | Result |
|---|---|
| Palette | No new colour pairs: the switches use night on accent (chosen) and dust on night; the refusal bars use the panel with a dust edge; type numerals reuse chapter 1's chips. No raw colours (lint and `palette_check`) |
| Honesty | The switches say differences between offers are the project's assumptions; whom to contact is badged "Real model, standardized", its ratio "illustrative", with the caveat that on 2010 the type order didn't hold; refusal levers are "untested idea" with the 2010 strictness caveat; chapter 3's calls are "AI-inferred, not a forecast", with "asked again" as the yardstick for chance and the 12-month wording finding |
| Keyboard | Switches and the call switch are radio groups (arrow keys, visible focus ring on the chosen label); the slider is a native range input |
| No sideways scroll | 375 px on every chapter (end-to-end) |
| axe | 0 serious or critical (end-to-end) |
| Lighthouse | 14/14 at the CI bar |
| Console | No errors |
