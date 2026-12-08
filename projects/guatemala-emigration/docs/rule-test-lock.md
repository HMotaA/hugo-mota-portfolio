# Step 3: locking the test departments (rule, committed before the draw)

Written and committed 2026-12-08, before `scripts/draw_test_departments.py` was run.

**What is drawn.** 4 of the 22 departments become the test set. Their 2018 outcomes are opened once, at step 9 of
the plan, as a sanity check only. The other 18 are the development departments: every audit, fit, tuning and
cross-validation uses them alone.

**Strata (fixed now).** Two splits at the median of the 22 departments, giving four strata:
- **earlier emigration:** the 1992–2002 department rate (`tasa_hogares_con_emigrante_pct`, Cuadro 16);
- **size:** households in 2002 (`total_hogares_C2`).

A department exactly at a median goes to the lower group (with 22 departments the median falls between two
values, so this cannot happen; the rule is stated anyway).

**Draw.** One department per stratum, uniformly at random, with Python's `random.Random(20261208)`; strata taken in
the order (high rate, large), (high rate, small), (low rate, large), (low rate, small); departments sorted
alphabetically inside each stratum before `choice`. Every department is eligible, the capital's (Guatemala)
included: a random draw is not edited afterwards.

**Lock.** The result is written to `config/test_departments.json` and committed. From then on, every script that
builds or reads a 2018 outcome writes the test departments' rows only to an ignored `sealed/` folder, never prints
them, and every audit and model reads the development rows only. Opening them before step 9 would void the test;
if that ever happens it is disclosed, never hidden.
