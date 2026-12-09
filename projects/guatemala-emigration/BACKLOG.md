# Backlog: Guatemala emigration

Ideas and later work, newest first. Nothing here is scheduled until it moves into the plan.

- **Interactive animated map (Hugo, 2026-12-08).** The 2018 file has coordinates for 99.1% of households (one point
  per populated place), so a map can animate departures by year (2002 to 2018) on the municipal centres or on cells.
  Limits, fixed before building:
  - **Timing:** it shows outcomes, so the 4 test departments appear only after plan step 9 opens them; before that,
    development departments only, or no outcome at all.
  - **Privacy:** never place points; each published cell holds at least 1,000 households and at least 10 emigrant
    households (the same thresholds as the plan's §6 and §6b guardrails), with complementary suppression, so small
    villages cannot point to families. Aggregates only, with the INE citation.
  - **Honesty:** departure years before about 2008 are recall-biased (plan §3); the animation says so on screen.
  - Goes through `ui-design` (one signature moment) and `ui-audit` before it is shown.
