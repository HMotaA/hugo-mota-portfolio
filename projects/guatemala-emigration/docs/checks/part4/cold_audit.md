# Cold audit of Part 4 (2026-12-14)

A fresh agent with no context read `docs/results-part4.md`, `docs/prereg-part4.md` and the first card, and recomputed
every number from `reports/`, `sealed/part4/` and the 200 refits with its own scripts. Everything matched except the
items below. Severity is the agent's; every item was reproduced by the author before it was fixed.

1. Major: the first C6 check applied the maps to already-mapped predictions (already fixed; same numbers).
2. Major: the intervals hold the map fixed; not disclosed. Fixed in §3 and §8.
3. Major: the pooled map's result was seen before it was chosen (prereg §10); not said in the doc. Fixed in §2.
4. Major: "average over places" is wrong for random effects at 0 (a typical place); in-sample choice undisclosed;
   raw model 107,298 against 126,202. Fixed in §3 and §8.
5. Major: run (b) called an upper bound and "finding held"; identity "other" falls 6–13%, departments 6, 20, 21, 22
   fall 8–20%; imputation spread up to 2.16%, not under 1%. Fixed in §5.
6. Minor: refit counts and ranks on a different measure (4, not 6; ranks 41 and 135). Fixed in §7.
7. Minor: locked-department summary hid an age misfit of 0.68 to 3.52 times. Fixed in §6.
8. Minor: rural-gap explanation untested. Now "possibly".
9. Minor: odds-ratio table selective; Holm column, education and farm work added, sign convention stated.
10. Minor: prereg §7 window and "still abroad in 2018" and "proxies" wording. Fixed in the opening and titles.
11. Minor: held-out ratios are against raw predictions. Said in §2.
12. Minor: development log loss 0.011253 is the pre-registered per-fold map. Labelled in §6.
13. Minor: F2 gain stated for raw only. Both now (5.4%, 4.4%).
14. Minor: "no schooling" is "none or pre-primary". Fixed in §5.

Card rows the agent changed: C2, C3, C5, C6, E1, F2, F4, F5.
