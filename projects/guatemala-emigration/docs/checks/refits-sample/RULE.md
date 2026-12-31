# Rule: do the spatial refits come back the same?

Written and committed on 2026-12-30, before any fit of this sample was run. The commit is local, so its date rests on this repository's history.

**What I already know:** the 20 fits of the first of the 200 subsets of departments came back with the same bytes on 2026-12-29. They are not in this sample.

**The question.** `reports/espacial_estabilidad/` rests on 4,000 fits: 2 neighbour graphs, 10 models, 200 subsets. Do they come back, byte for byte, from the files in this repository?

- **The sample:** 150 of the 3,980 fits not repeated yet, a simple random sample without replacement. The list is every (graph, model, subset number 1 to 199), sorted, and the draw is Python's
  `random.Random(20261230).sample(list, 150)`.
- **The run:** `run_job` of `src/spatial_refits.py`, unchanged, on the study's Mac, in the order drawn, with single-threaded linear algebra. No new fit starts after 17:00 local time. If time runs out, the fits done are the
  first ones drawn. The page then gives that number, not 150.
- **The comparison:** each result file against the study's own file for the same fit, all bytes.
- **What counts as the same:** the same bytes, nothing less. A fit that fails, or that has a file of another size or content, counts as different.
- **If any differs:** its largest difference is reported beside the count, with the cause if it is found. No fit is run again to get another answer.
- **What it cannot show:** a match says that the computation repeats on this Mac. It says nothing about whether the model is right, or about another computer.
