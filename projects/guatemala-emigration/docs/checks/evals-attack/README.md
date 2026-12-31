# Attack on the AI evaluation claims, 2026-12-26

First run on commit ec29cf0. The Mac restarted at 09:14 and wiped those scripts, so everything in `recompute.out` was computed again
on 6c8cb64 (the evaluation files and wording below did not change). Script: `recompute.py` (run from the project folder; own code, imports none of the study's
scorers). `index_old.jsonl` is the answer key at 3be3f28; its hash matches the rule. No model was run, no sealed or private
file was opened. Items marked (first run) come from my notes; their script is lost.

## 1. Numbers

| Claim | Published | Recomputed |
|---|---|---|
| Qwen, Claude, whole-row, representative | 64/2,315; 51/2,351; 283/2,315 | same |
| Network: three seeds, repeat, no-A1; SVM | 28, 28, 29, 27, 28; 309 of 2,500 | same |
| Hard set: Qwen, Claude, network, SVM; Vision's error | 151/209, 150/187, 133/209, 87/209; 38.8% | same |
| Votes, cells covered (wrong) | 2,330 (3); 2,460 (4) | same |
| Columns accepted; cells; wrong | 76 and 80 of 120; 1,139 and 1,142; 2 and 0 | same |
| H2, two-reader vote minus Claude | -17.1 (-22.6 to -10.6) | -17.1 (-22.6 to -10.7) |
| R3 calibration error | 0.0038 on 21,869 | same |
| R4 coverage gain; network minus SVM | 2.0 to 8.79; -13.68 to -8.98 | 2.2 to 8.54; -13.65 to -9.02 (other seed) |
| Weighted Qwen, Claude | 2.1%, 1.7% | 2.14%, 1.69% |
| Machine decoy rounds; Claude sheets counted | as listed; 274 of 288 | same |
| Planted pairs that cancel | 0.53% | 0.53% of 20,000, simplified own simulation (first run) |
| Unchecked columns | 3/2,973; 9 in all; 31 first-pass differences | same, from the raw answer sheets |
| Reading desk D3 | 0 of 4, then 4 of 4 | same marks, read from saved answers (first run) |
| Assistant, sealed | 29/40, 35/45, 29/30, 29/29, 0, 1, 75/80 | same, from the scorer's saved per-question flags only |

No published number differs.

**Not recomputed.** Whether each sealed answer was right (answers and key are not in the repository). That the sealed half was opened
once. The error-budget draws (not in git; only the 200-of-200 table is). Reading speeds. The mismatch review's 258 of 262
controls (private key). The look that found 39 of 41 crops cut. Claude's blindness, beyond the saved tool-use table.

## 2. Attacks that failed

- **Leakage:** the network's error on numbers of 4 or more digits is 2.0% whether or not the same number occurs on a training page.
  Its training code refuses test pages (read, not run).
- **Eligible sets do not flatter.** On the 185 cells left out for Qwen it misread 1 (0.5%). Putting back Claude's 101 cells from
  discarded sheets gives 54/2,452 = 2.20%, against 2.17%.
- **Different cells do not make the ranking.** On the 2,214 cells all share: Qwen 2.66%, Claude 2.21%, network 1.13%. Paired by page,
  Qwen minus Claude is 0.45 points (-0.05 to 0.97), so those two can't be separated; Claude minus network is 1.08 (0.46 to 1.90).
- **Strict parsing** costs Qwen little: reading "2.977" as 2,977 gives 2.51%, not 2.76%.
- **Clustering by page** is respected in the reader bounds. The assistant's intervals ignore shared question forms; its doc says so.

## 3. Weaknesses, by weight

**W1. The assistant's result reads better than it is.**
- A program that refuses every question would pass 4 of the 7 bars (H3, H5, H6, H7); the assistant passes 3. The results doc gives the
  baseline's scores but not that count. The README and the site leave the baseline out.
- The 40 "exact number" questions mix two tasks. Ten "scan" questions look up a published table, and in the public dev half all ten
  name the table and column code (first run). They score 10/10. The other 30 score 19/30 = 63% (46% to 78%).
- Refusal precision, 29/29, leaves out 5 answerable questions that ended as an "invalid_output" refusal. With them it is 29/34 = 85%, under
  the 90% bar. The definition was fixed in advance, so the pass stands; both figures should be shown.
- The site shows 12 passing answers and no failing one. By the saved flags 60 of 80 pass every check (75%, 65% to 83%). Twelve drawn at
  random would all pass about 2% of the time. The missed bars are named without their size.
- "Passed every check" is not "right". q038 asks for women emigrants "in total"; the answer covers 18 of 22 departments and does not
  say so. The other four hold 16% of the listed emigrants of 2013-2018. The site adds an editor's note, but the answer counts as exact; without
  it H1 is 28/40. How many other expected answers share this flaw is unknown.
- All 80 public dev questions are in English (first run).

**W2. "Checked against printed totals" is weaker than the README makes it sound.**
- 24 cells marked "verified" were or look wrong: 15 corrected, 9 in table C2 still published (six corrected later that day, D-44). The column check could not see them. The site
  says it can't catch misreads that cancel; the README does not.
- The 0.10% leaves out 6 of the 9. Every cell of those columns was read, so the share that looks wrong is 9/2,979 = 0.30% (0.16% to
  0.57%; resampling whole columns, 0.07% to 0.63%). In C2 it is 9/662 = 1.36% (0.72% to 2.56%).
- 8 of the 24 were filled as the total minus the rest, or picked as the reading that made the column add up. So the 0.53% chance
  that two random errors cancel does not describe how these arose.
- No model uses the nine columns, so no emigration finding moves.

**W3. "Representative" means cells that were already solved.**
- The draw is from 21,367 of the 22,619 count cells on test pages (94%): columns that already added up. Hard cells, page 89, derived
  cells and cells with no box are out. On hard cells Qwen is wrong on 28% and Claude on 20%; the README leaves this out.
- Rough bound for all test-page cells: Qwen 2.4% to 3.6%, Claude 1.9% to 2.7% (the low ends are not kept in a table). The high end assumes every left-out cell is as hard as the
  hard set. The headline's size is about right; the word is not.
- The network's miss is a near tie. On all 21,367 cells its seeds misread 1.07%, 1.03% and 0.98% (corrected key 1.04%, 1.01%, 0.95%).
  The sample weighted back gives 0.79% (0.46% to 1.16%), which would have met R1. The M1 doc gives weighted figures; the M2 doc does not. The
  miss stands under the rule, but this should be disclosed.

**Smaller**
- R3 could hardly fail: claiming 100% confidence on every cell scores 0.0127, under the 0.02 bar. The confidence is still useful: the 96% of
  cells at 0.99 or more are 0.17% wrong.
- R5: the network beat Vision by 5 of 209 cells (-6.2 to +11.0 points): 13 behind on page 89, 18 ahead elsewhere. The hard set came from
  columns the first extraction, mostly Vision, could not close, which favours the network.
- Decoys are ordinary cells, so the gate tests accuracy, not blindness. The whole-row reader passed at 90.4% and misread 12.2%. A Claude
  sheet from a reader with a true 10% error would pass 79% of the time.
- The error budget passes by construction. The docs and the findings list say so; the Limits line does not.
- D3 has 4 cells with one cause. The doc already says it shows little.

## 4. Wording to change

| Where | Now | Put |
|---|---|---|
| README.md:78-79 | "On a representative sample of cells" | "On a sample of cells whose columns already added up"; add "On hard cells Qwen got 151 of 209 right and Claude 150 of 187." |
| README.md:80 | "checked against the report's own printed totals" | add ", which can't catch misreads that cancel: 15 were corrected, and 9 more cells look wrong and are still published" (six corrected later that day, D-44) |
| README.md:83 | "it passed three bars and missed four" | add "Refusing every question would have passed four. Without 10 table look-ups, exact numbers were 19 of 30." |
| README.md:85 | "chosen from those that passed every check" | "12 of the 60, out of 80, that passed every automatic check" |
| site/src/desk/DeskTickets.tsx:54 | "chosen from the answers that passed every check" | "chosen from the 60 of 80 answers that passed every automatic check; the 20 that failed are not shown" |
| site/src/findings/words.ts:157 | "sampled cells" | "sampled cells from columns that already added up" |
| site/src/limits/Limits.tsx:13 | "none changed a model input" | add ", which the method made likely: only misreads that keep a column's total could be drawn" |
| docs/results-extraction.md:23 | "read 97% to 98% of cells right" | add "in the representative set, and 72% and 80% of hard cells" |
| docs/results-unchecked-columns.md:22 | 0.10% first | "9 of 2,979 cells (0.30%) look misread; 3 of them (0.10%) are new" |
| docs/results-agent.md:16 | "misses four of its seven bars and passes three" | add "a program that refuses everything passes four" |
| docs/results-reader.md:10 | R1 miss | add 0.79% weighted, and 0.98% to 1.07% on all 21,367 cells, "computed after" |

## 5. A stronger evaluation

1. Draw from every printed cell, hard and boxless ones included, with truth from two independent people.
2. Fix the cut crops first, then score the reader apart from the crop.
3. Have a second person check each question's scope and expected answer; add Spanish, and new question forms in the sealed half.
4. Set bars that a refuse-everything or always-confident system fails; run each question several times.
5. After the run, publish every question, answer and failure, with withheld figures masked.
