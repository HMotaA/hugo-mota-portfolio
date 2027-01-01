# Do the spatial refits come back the same?

Run on 2026-12-30 and 31 by Claude Code, on the study's Mac, under two rules, each committed on the author's computer before its fits and not changed: [RULE.md](RULE.md) for a random sample and [RULE-rest.md](RULE-rest.md) for all that was left.
The public history was condensed, so it cannot show that order ([why](../../../CHANGELOG.md#2026-12-27-about-this-days-history)).

**Yes, all 4,000.** Each result file has the same bytes as the study's own. No fit failed, none was cut off and none was run twice.

| | Fits | Same bytes |
|---|---|---|
| First subset, 2026-12-29 (not random) | 20 | 20 |
| Random sample of 2026-12-30 | 150 | 150 |
| All the rest, 2026-12-30 and 31 | 3,830 | 3,830 |
| **All** | **4,000** | **4,000** |

- **This is a count, not an estimate.** The sample came first and would have missed a few that differ; with the rest done, nothing is left to sampling.
- **What it shows:** the same code and the same inputs give the same numbers again on the same Mac.
- **What it does not show:** that the model is right, that each fit found its best answer (`../fit-audit/` looked at 6 of the 4,000 for that), or that another computer gives the same bytes.
- **How it was compared:** all bytes of each file. The 3,980 files of the last two rows were compared again on 2026-12-31 with a second script (SHA-256), with the same counts: no fit is in both rows, and none of the files is a copy or a link made by the study's run. The 20 of the first row were not compared again.
- **The code:** a frozen copy of the commit of RULE-rest.md. Since then one thing changed in `src/spatial.R`: how it finds its own folder when the path has a space. The fit is the same, and so are its inputs.
- **Time:** 88 hours of fits, side by side in under 10 hours.

The counts are in `counts.csv`. The study's own 4,000 files, the repeated ones and the scripts that ran and compared them are not in this repository. The rules give both draws in full, and `src/spatial_refits.py` holds the fit.
