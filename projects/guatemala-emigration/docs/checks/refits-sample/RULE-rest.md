# Rule: repeat the 3,830 spatial refits that are left

Written and committed on 2026-12-30, before any of these fits was run. The commit is local. [RULE.md](RULE.md), the rule of the first sample, stays as it is.

**What I already know:** 170 of the 4,000 fits were repeated, and all 170 came back with the same bytes. I expect the rest to do so too.

- **The fits:** every (graph, model, subset number 1 to 199) that is not among the 150 of RULE.md, sorted: 3,830.
- **The order:** random, drawn once with Python's `random.Random(20261231).sample(list, 3830)`. So wherever the run stops, the fits from the start of the order up to the first one missing are a simple random sample of the 3,830.
  If it stops early, the page gives that number for the sample, and all finished fits beside it.
- **The run:** `run_job` of `src/spatial_refits.py`, from a frozen copy of this commit, on the study's Mac, with single-threaded linear algebra. The number of processes may change during the run; it does not enter any fit.
- **What counts as the same:** a result file with the same bytes as the study's own file for that fit. Nothing less.
- **What counts as different:** any other content, and any fit that ends in an error or without finite estimates.
- **A difference is reported,** with its size and, if found, its cause. The first result of a fit is final: no fit is run again until it agrees.
- **A fit that was cut off** (the Mac restarts, or a signal ends R) has given no result. It is run again when the run goes on, and each one that the log shows is counted on the page.
- **What it cannot show:** that the model is right, or that another computer gives the same bytes.
