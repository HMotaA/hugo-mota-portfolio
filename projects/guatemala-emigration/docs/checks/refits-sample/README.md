# Do the spatial refits come back the same?

Run on 2026-12-30 by Claude Code, on the study's Mac, under the rule in [RULE.md](RULE.md), which was committed first, on the author's computer, and not changed. The public history was condensed, so it cannot show that order ([why](../../../CHANGELOG.md#2026-12-27-about-this-days-history)).

**Yes, all 150 of the sample.** Each result file has the same bytes as the study's own. No fit failed, none was left out for lack of time and none was run twice.

| | Fits | Same bytes |
|---|---|---|
| Random sample of 2026-12-30 | 150 | 150 |
| First subset, 2026-12-29 (not random) | 20 | 20 |
| Not repeated | 3,830 | not known |

- **How the sample was drawn:** simple random sampling without replacement from the 3,980 fits not repeated before, seed 20261230. It took two hours with 2 processes.
- **What 150 of 150 allows** (computed after): if 78 or more of the 3,980 fits differed (2.0%), a sample like this would miss them all at most 5 times in 100 (hypergeometric distribution). Fewer could still differ.
- **What it does not show:** that the model is right, or that another computer gives the same bytes.

The study's own 4,000 files and the script that ran the sample are not in this repository. The rule gives the draw in full, and `src/spatial_refits.py` holds the fit.
