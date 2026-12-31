# Rules audit, clause by clause (2026-12-26, commit 6c8cb64)

441 clauses from 27 rule files, in `clauses.csv`: 361 followed, 54 departed and disclosed, 10 departed and not disclosed
(7 distinct departures), 16 not checkable. `notes/` and `build.py` rebuild the table. Only testable clauses are rows.

**No undisclosed departure changes a verdict.** One can change a headline count (2).

| # | Rule | What was done instead | Could a verdict change? | Line to add |
|---|---|---|---|---|
| 1 | docs/prereg-part2.md:187, unadjusted failures of the diagram checks are reported too | Round 2 has 3 of 13 (p 0.015, 0.021, 0.022). The text says only "all 13 were uninformative" | No verdict. The sentence "neither supports nor contradicts" is weaker | "Before the Holm adjustment, 3 of the 13 second-round checks failed (border and education, capital and services, Mayan language and urban share)." |
| 2 | docs/design-part3.md:137, a look-alike has `PEI1` not "yes" | The code asks only that nobody left in 2008-2018 by the upper bound (src/lookalikes.py:61) | No. 449,116 falls by at most 24,871 (5.5%) | "Up to 24,871 of the households counted as having no emigrant answered yes, for departures before 2008; the design's note in brackets would exclude them." |
| 3 | docs/design-part3.md:70, test-department households assigned after; D-30 promised the rows after Part 4 | Never published; section 4 says nothing is open | No. Types were fixed on development data | "The 4 test departments' households were to be added after Part 4 opened them. This was not done." |
| 4 | docs/rule-gap-map.md:36 and :55, plan:172 | The site's map lacks the slope and coverages, the note on binomial noise, the intervals and the "computed after" label. The results document has them | No | On the map: "Computed after the comparison. The model's slope is 0.70 (limits 0.8 to 1.2); its 90% intervals covered 88.3% of development municipalities. They leave out sampling noise. Intervals are in the linked table." |
| 5 | docs/prereg-part4.md:130, docs/design-part4.md:137, "still abroad in 2018" in every title | Missing from the document's title, section 4 and section 2's table | No | Add "people still abroad in 2018" to those titles |
| 6 | docs/rule-part4-addback.md:39, no other output is recomputed | Crude rates by household size were computed and published | No. They agree with the verdict | "The rule said no other output would be recomputed; these crude rates are an extra check." |
| 7 | docs/rule-compute.md:4, every heavy-job brief states the rule | B-068, B-075 and B-134 do not mention it | No | A line in briefs/LOG.md |

## Order and edits (git)

- Every rule's first commit is an ancestor of the first commit of its result.
- All `prereg-*` and `rule-*` files were only appended to, except one line of rule-remittances.md, replaced before any
  result and disclosed there. The plan was edited in place four times before any model, each dated in the text; the
  design notes changed only before approval.
- The commit order can't show runs made and not committed.

## Limits

- Values recomputed: the prediction scores and intervals, the stability flags, the diagram-check counts, the test-department
  draw, the remittance intervals, Part 4's thresholds and calibration flags, the sealed agent counts, several Wilson intervals.
- Many "followed" rows rest on reading the code or on the study's own document; the evidence column says which.
- Not run: any model, the tests, the suppression attack. Not opened: sealed files, private keys, the 2018 microdata.
- After a restart the table was rebuilt from notes; line numbers were found again in this commit.

## Note, 2026-12-30

`clauses.csv` marks "Delaunay, edges over 100 km dropped, rebuilt in the fold" as followed. The rule's words allow two readings, and this audit did not say so. The code drops the edges of the municipalities left out; it does not triangulate again.
Under the other reading model (c) is calibrated, and still does not beat the baseline (`docs/checks/fold-graph/`). The verdict in the table stays, with this note beside it.
