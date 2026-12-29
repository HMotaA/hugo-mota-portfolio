# Rule: heavy jobs use the Mac fully, safely (Hugo, 2026-12-14)

Hugo's standing rule for all future code in this project: heavy jobs use the machine's resources as fully as they
safely can, so they finish quickly. Every coder brief for a heavy job states it, and the judge checks it.

## What "fully, safely" means here

- **Parallel across cores.** Independent fits (folds, refits, imputations, seeds) run at once: a thread pool when
  each fit is its own R process (R's `bam` is single-threaded here: "openMP not available"), a process pool for
  Python-only fits. The Mac has 20 cores.
- **Sized by memory, not only cores.** Workers = min(cores − 2, free memory ÷ measured memory per fit), measured on
  one fit first. Leave room for Qwen to load in LM Studio (its model takes about 37 GB) unless Hugo says it is not
  needed that day. Never unload a model the job did not load.
- **No needless disk writes.** Temporary files only where a tool needs them (R reads CSV); one folder per job; no
  copies of the full frame per worker when one shared copy works.
- **Same answers as a serial run.** Fixed seeds per task (never per worker), results gathered in task order, each
  result written to a part file and then renamed, resumable. A test proves parallel output equals serial output on
  inputs that differ per task, and a barrier test proves tasks really run at once.
- **Measure, then report:** the time per task and the speed-up, in `briefs/LOG.md`.

## Where it is already done

- Run (b)'s 20 imputation fits (B-043) and the 200 department refits (B-044, B-045), thread pools with a `workers`
  argument; the amended final run used 3 workers.
