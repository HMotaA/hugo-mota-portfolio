# How firm is each headline sentence of Part 3?

**Exploratory, computed after.** The rule ([RULE.md](RULE.md)) was committed before any result here; that commit is only on the author's computer. The public copy, with its two amendments, was made on 2026-12-28; the public history was condensed, so it cannot show that order ([why](../../../CHANGELOG.md#2026-12-27-about-this-days-history)). 18 development departments only; the 4 set-aside departments and every sealed file stayed closed.
Associations between groups or places, never causes. Some of these findings change noticeably when one department is left out. This page names no department.

## Answer

- **Of 23 sentences, 10 hold, 11 are fragile and 2 do not hold.** Nine were too strong as printed; the pages were reworded on 2026-12-28 (below). The table judges the words as they were.
- **Household types: the types are firm, what is said about emigration is not.** Three types come back without each department, with departments resampled and without the add-back. Type 3's high emigration (1.9 times the average)
  survives every department left out (at least 1.5 times the average each time), but only while emigrants are put back into their household.
- **Municipal types: weaker than the page says.** The best split jumps between two answers when one department leaves. "No stable type" stands in all 18 refits.
- **Two sentences do not hold:** that the better municipal split is "even less stable", and that earlier emigration is "about the same" in both types, which the data cannot show.
- **Emigrant tables: firm.** Young men as the largest group, the later rise and its steepness among minors hold whichever one department is left out.

## Verdicts

*Left out*: smallest and largest value over the 18 refits without one department, or words (those cells are empty in `numbers.csv`). *Department interval*: 95%, delete-one-department jackknife. A dash: not given, or does not apply.

**What the verdict words mean.** A sentence is tested up to three ways, where they apply: with each department left out, with departments as the unit, and without putting emigrants back. *Holds*: the full data show it and it passes every test that applies.
*Fragile*: the full data show it, but it fails at least one. *Does not hold*: the full data do not show it, or it fails both tests on departments. `verdicts.csv` gives the verdict only, not the test that failed. S6 fails with a department left out, the only one of the three tests that applies to it (added 2027-01-01).
**Holds** is about the reading, not the size: every row that holds is only suggestive about how large the difference is, because one department can change the size noticeably (see the top).

**Municipalities**

| | Sentence | Full data | Left out | Department interval | Verdict | As printed |
|---|---|---|---|---|---|---|
| S1 | No number of types passes the rule | none | none, 18 of 18, both searches | – | **holds** | fair |
| S2 | One type had 2.1 times the other's share | 2.11 | 1.62 to 3.54 | 0.42 to 10.54 | **fragile**: the interval includes 1 | fair, the page says so |
| S3 | The data cannot rule out no gap | true | true in 14 of 18 | both include 1 | **fragile** | too strong |
| S4 | The better split is less stable; ratio 2.28 | agreement 0.28; 2.28 | under 0.8 in 7 of 18; 1.60 to 2.52 | ratio 0.75 to 6.91 | **does not hold** | too strong |
| S5 | Earlier emigration is about the same in both | 0.05 points | −0.85 to 1.78 | −5.6 to 5.7 | **does not hold** | too strong |
| S6 | The two best splits do not agree (diagonal, full covariance) | 0.59 | – | – | **fragile** | too strong |
| S7 | "More than predicted" is mostly in the western highlands | 12 of 15 | over half, 18 of 18 | – | **holds**, by a weaker test | fair |

**Households.** "Without the add-back" gives two values: with the published types kept, then with the types fitted again.

| | Sentence | Full data | Left out | Department interval | Without the add-back | Verdict | As printed |
|---|---|---|---|---|---|---|---|
| S8 | Three stable types | 3 | 3 in 18 of 18; agreement 0.98 or more | resampled: agreement 0.98 (0.94 to 1.00) | 3; agreement 0.99 | **holds** | fair |
| S9 | Type 3 about twice as often as all | 1.89 | 1.5 or more in all 18 | 1.44 to 2.49 | 1.03; 1.07 | **fragile**: the count | fair, the pages say so |
| | the same, against the others | 2.29 | 1.5 or more in all 18 | 1.67 to 3.15 | 1.04; 1.08 | | |
| S10 | Type 3 has the highest share (ratio to the next) | 1.92 | above 1 in all 18 | 1.39 to 2.64 | 0.84; 0.88 | **fragile**: the count | fair, the page says so |
| S11 | Without the add-back the gap goes | 1.03 | between 0.8 and 1.25 in all 18 | 0.79 to 1.35 | 1.07 (0.74 to 1.54) with types fitted again | **holds** | fair |
| S12 | Without the add-back, type 2 is highest (ratio to the next) | 1.19 | above 1 in all 18 | 0.86 to 1.65 | 1.14 (0.72 to 1.80) with types fitted again | **fragile** | too strong |
| S13 | Part of the gap is size (per person over per household) | 0.59 | 0.58 to 0.59 | 0.56 to 0.62 | 0.46; 0.46 | **holds** | fair |
| S14 | Type 3 is above its department's share | 18 of 18 | all | – | 4 of 18; 5 of 18 | **fragile**: the count | too strong |
| S15 | More rural (points) | 19.8 | above 0 in all 18 | 7.9 to 31.7 | 19.4; 19.3 | **holds** | fair |
| | in municipalities with less schooling in 2002 (index) | −1.05 | below 0 in all 18 | −1.96 to −0.14 | −1.03; −1.02 | | |
| S16 | Fewest goods, most remittances | below | below | below | below | **fragile** | too strong |
| S17 | Secondary schooling least often (points to the next) | −16.4 | below 0 in all 18 | −26.7 to −6.2 | −16.0; −16.5 | **holds** | fair |
| S18 | 449,116 look-alikes (per 100 households) | 15.9 | not always within a tenth | 8.5 to 23.2 | 15.9; 15.7 | **fragile** | too strong: the interval is far wider, and the page did not say so |
| S19 | 90% of type 3 had no emigrant | 90.2% | within 3 points in all 18 | 85.0% to 95.4% | 93.4%; 93.3% | **fragile**, just over two bars | too strong |

S16, type 3 against the nearest other type, in points. The sign is the same in all 18 refits:

| | Full data | Department interval | Without the add-back |
|---|---|---|---|
| Earth floor | 18.8 | 10.1 to 27.6 | 19.5; 19.3 |
| Cooking with firewood | 30.4 | 15.8 to 45.0 | 29.9; 29.8 |
| Fridge | −22.4 | −34.5 to −10.3 | −22.8; −22.6 |
| Internet | −11.3 | **−24.0 to 1.3** | −11.3; −11.3 |
| Regular remittances | 2.1 | **−1.2 to 5.3** | **−0.9; −0.7** |

**Emigrants** (listed emigrants, so the add-back does not enter)

| | Sentence | Full data | Left out | Department interval | Verdict | As printed |
|---|---|---|---|---|---|---|
| S20 | Men 18–29 are the largest group (ratio to the next), 2008–2012 | 1.64 | 1.60 to 1.70 | 1.47 to 1.82 | **holds** | fair |
| | 2013–2018 | 2.19 | 2.13 to 2.25 | 1.98 to 2.43 | | |
| S21 | More left later, per year | 2.29 | above 1.5 in all 18 | 1.66 to 3.16 | **holds** | fair, the page warns of recall |
| S22 | The rise is steepest among minors (ratio of ratios) | 1.89 | 1.79 to 1.99 | 1.58 to 2.26 | **holds** | fair |
| S23 | More rural than urban emigrants | 1.57 | above 1 in all 18 | 0.72 to 3.44 | **fragile** | fair: the page prints two counts, no comparison |

**Not tested:** that the 65 test municipalities point the same way (needs the closed departments); the municipal remittance shares and the number of flags (counts of places); the agglomerative check. S7 keeps the published flags: the gap map's model
was not refitted.

## What is behind the verdicts

- **The municipal split hops.** With the longer search, 11 refits without a department keep the better split (agreement 0.8 or more) and the other 7 give the published one. With the study's own search, most keep the published split and the rest do not.
  So the 0.28 for the better split is not firm either: without one department, the best split passes the resampling test in 11 of 18, and in 10 with an independent review's random seeds. It still fails the rule, because more types keep improving the fit.
- **S3.** In three of the four refits where the interval leaves 1 out, the types had changed. In the fourth its low end is 1.00. This is no evidence of a gap.
- **S5.** The rate is one number per department, so 18 values carry the comparison. With the longer search the difference stays under 1 point in every refit, and the interval is still −3.1 to 3.6.
  The interval in the table, −5.6 to 5.7, includes refits in which the types change. With the published types kept it is −3.5 to 3.5 and the difference stays under 1 point in all 18, so S5 would then be "fragile". The data still cannot say.
- **S11 holds in a weak sense:** without the add-back the data show no gap, but a type-3 share 21% lower or 35% higher than the average would also fit. The rule asked less of this sentence than of S5.
- **Inside each department** (`inside.py`, `inside.json`, added after the review; types kept): without the add-back, type 2 has the highest share in 18 of 18 departments. Type 3 has the least internet in 18 of 18, with and without the add-back; it is also the most rural and the least schooled in 18 of 18.
  It has the most remittances in 9 of 18, and in 3 of 18 without the add-back. So the direction of S12 and of the internet gap is firm and only their size is not. The verdicts stay, because the rule asks for the pooled interval.
- **S13 is close to arithmetic.** Counted per person present in 2008, type 3 had 1.35 times the others' emigrants (0.95 to 1.92). So these data cannot say whether any gap is left after size. Without the add-back it is 0.48 (0.34 to 0.68), the reversal that Part 4 found.
- **S18 cannot move with the add-back alone:** a look-alike has no emigrant to put back.
- **The jackknife is a rough screen, not an exact 95% interval.** Its width can rest on few departments, not on 17 degrees of freedom. Trust it roughly for ratios of household types and of emigrants (S9, S10, S12, S21, S22), where it is somewhat too narrow.
  Do not trust it for gaps in points (S15 to S17), nor for the municipal types (S2, S4, S5), which jump from one refit to the next. In the review's made-up worlds it covered less than the promised 95%, and clearly less for some gaps in points.
- **Beside the bootstrap.** With whole departments resampled and types kept (`numbers.csv`, `boot_`), internet (−15.2 to −4.5 points) leaves out no difference, and so does the jackknife on the odds scale (0.39 times the nearer type's odds, 0.24 to 0.63); remittances (−0.5 to 4.2) and type 2 without the add-back (0.99 to 1.53) do not.

## Rewording of the pages (applied on 2026-12-28)

All are on the pages. Items 1 and 2 are shorter in the README, which must not grow; the words may differ a little from those below where a page
had to stay readable. The optional one at the end was not applied.

**`README.md`, finding 3**
1. "When whole departments are resampled, the 95% interval is 0.91 to 3.61, so the data cannot rule out no gap." now has after it:
   > Without some departments, types change: do not read its size (computed after).
2. "a better 2-type split is even less stable (ratio 2.28, 0.98 to 3.74). The conclusion is the same." became:
   > a better 2-type split exists (ratio 2.28, 0.98 to 3.74), but in 7 of 18 refits without one department the first is best again. Same conclusion.

Changed again after an independent review the same day: "It is not stable either" was added.

**`docs/results-part3-municipios.md`**

3. The bullet "**The conclusion stands, and is firmer:** no number of types is stable. The better split returns in resamples even less often (median 0.28, under the bar of 0.8), so two types no longer pass the resampling test either." became:
   > **The conclusion stands:** no number of types is stable, also when any one department is left out. The better split returns in resamples less often (median 0.28, under the bar of 0.8), but that figure is not firm: without one department, the best split passes this test in 11 of 18 refits (10 with other random seeds), and in 7 of the 18 the best split is the published one again (computed after, `docs/checks/part3-lean/`).
4. The two sentences "so the data still cannot rule out no gap" (top) and "so the data cannot rule out no gap" (Reading): after each, add:
   > The types change when some departments are left out, so the size of the gap should not be read.
5. "Earlier emigration, a department-level figure, is about the same in both types (6.2% and 6.3%). The 2018 gap is therefore not simply "places that already sent people", though a department-level rate is a coarse measure." became:
   > Earlier emigration, a department-level figure, averages 6.2% and 6.3% in the two types. With departments as the unit, the difference could be anywhere from −3.5 to 3.5 points with these types, and from −5.6 to 5.7 if the types are fitted again each time, so these data cannot say whether the 2018 gap is simply "places that already sent people".
6. "with better fits of both mixtures the adjusted Rand index is 0.59, under the bar of 0.8." became:
   > with better fits of both mixtures the adjusted Rand index is 0.59, under the bar of 0.8. This is fragile.

**`docs/results-part3-households.md`**

7. "Within each of the 18 departments, type 3's share is above the department's own share" became:
   > Within each of the 18 departments, type 3's share is above the department's own share when emigrants are put back; when they are not, in 4 of the 18
8. The sentence on refitting k = 3 with each department left out reads:
   > a type-3 share between 5.9% and 8.3%, above the 3.83% development share every time
9. "and type 2 has the highest share (4.71%)" became:
   > and type 2 has the highest share (4.71%). It is also highest inside each of the 18 departments, though the size of its lead over the next type is uncertain (1.19 times; 0.86 to 1.65 with departments as the unit)
10. "Type 3 has the fewest goods and the most remittances:" became:
    > Type 3 has less of 11 of the 13 goods asked about (not the stove or the temazcal). Its regular remittances are the highest only when emigrants are put back, and with departments as the unit that lead cannot be told from none (2.1 points, −1.2 to 5.3; without the add-back −0.9). Its gap in internet is there in each of the 18 departments, but its size is uncertain (−11.3 points):
11. "90% (419,025, below) had none by that same upper-bound test, and 93% by the main definition." became:
    > 90% (419,025, below) had none by that same upper-bound test (85% to 95% with departments as the unit; 93% without the add-back), and 93% by the main definition.

12. Look-alikes, added after the review, after "or the choice of the high type.":
    > With departments as the unit it would be far wider: about 241,000 to 658,000.

**Optional, not a correction.** README finding 4, "Part of the gap is size alone: more people could leave." could add:
> Per person, type 3 had 1.35 times the others' emigrants (0.95 to 1.92), so the data cannot say whether any gap is left (computed after).

## Can the check fail?

Yes (`plant.py`, `plant.json`; made-up data). An excess placed in one department gives a ratio of 1.67 that falls to 0.99 without it: flagged as leaning on one department and as "does not hold". The same kind of excess in every department (1.88; 1.87 to 1.89) comes out
as "holds". Every renumbering of the types is undone by the matching.

## Checks

- **The published numbers came back** at their printed decimals (`proof.csv`, 37 numbers).
- **A second program** (SQL, `verify.py`) recomputed eight of the household numbers, in full and without each department, with and without the add-back: 304 values agree.
- **A second search** from other starts (`confirm.py`) found no better answer (worst gap 0.07 log-likelihood units) for any of the 76 fits behind the verdicts: the longer diagonal, the full-covariance, and the household types with and without the add-back. The published search is known to stop short; it is kept because its types are the ones on the page. The four families are in `docs/checks/fit-audit/fits.csv` as `P3L-...`, and are not in the totals of that check's page.
- **A limit of the 18 deletions:** they are 18 chances to fail, so one failure can be chance. A jackknife over 18 unequal departments is itself approximate, most of all for types that jump.
- **An interval for a census count** asks how the number would differ for other departments like these; it is not a counting error.

## Changes from the rule

- The first run of the proof missed on two rows, by my own error: a difference of rounded shares (−16.5 for −16.4), and the look-alikes counted with this check's longer stop rule (449,500) instead of the published fit (449,116). Both now compare like with like.
  The refits use the longer stop.
- **After an independent review** (2026-12-28): S18 is marked "too strong", as the rule asks; five statements were reworded; `inside.py` was added. No verdict changed.
- **S6 was counted again** (now also an amendment in RULE.md). With 300 starts, 4 of the 19 full-covariance fits stopped up to 11.8 units short, and S6 came out as "holds". With 2,000 starts it is "fragile". The rule had not said how many starts these fits get.
- `numbers.csv` gives no interval for an agreement index.
- **The proof first left out five sentences** (S3, S8, S10, S13, S22). A code review found it, and their 12 numbers were added: all came back, and no verdict changed. For S3 the published 20,000 draws are used, not this check's 2,000.
  S13 prints no number of its own, so its row checks the size it rests on (99% of type 3 with 5 or more people).

Tolerances, planted tests and the review's own runs on this page were printed by the scripts, not saved in a table.

## Methods, by exact name


- **Municipal types:** Gaussian mixture, diagonal covariance (scikit-learn, expectation-maximisation), on 11 inputs standardised again in each refit, with principal components fitted again. Published search: 20 k-means starts. Longer search: 300 starts, half k-means and half random rows,
  every variance at least 0.001. Full covariance: 2,000 starts, no direction narrower than 0.001. Number of types by the plan's rule: BIC gain, median adjusted Rand index of 200 bootstrap refits (5 or 50 starts), smallest size.
- **Household types:** latent class analysis by expectation-maximisation (`src/lca.py`), 20 random starts, long stop rule. Stability: 200 multinomial refits, and 200 bootstrap samples of whole departments.
- **Matching:** Hungarian method on shared households or municipalities; the two municipal types are named by mean Maya share, and the two ways never differed.
- **Intervals:** delete-one-department jackknife, Student's t with 17 degrees of freedom, on the log for ratios; percentile bootstrap of departments, 2,000 draws.
- **Seeds:** 20261228 (plants 20261229) and the study's own.

## Files and how to repeat

In order, from the project root; SCRATCH is a folder outside the repository, which keeps counts by department. `build.py` needs INE's 2018 files.

```bash
.venv/bin/python docs/checks/part3-lean/plant.py
.venv/bin/python docs/checks/part3-lean/build.py RAW_DIR SCRATCH
.venv/bin/python docs/checks/part3-lean/homes.py SCRATCH 4      # about 10 minutes
.venv/bin/python docs/checks/part3-lean/munis.py SCRATCH 4      # about 35 minutes
.venv/bin/python docs/checks/part3-lean/report.py SCRATCH       # proof, verdicts, numbers (.csv), types.json
.venv/bin/python docs/checks/part3-lean/verify.py SCRATCH
.venv/bin/python docs/checks/part3-lean/confirm.py SCRATCH 4
.venv/bin/python docs/checks/part3-lean/inside.py SCRATCH
```

Tests: `tests/test_part3_lean.py`.
