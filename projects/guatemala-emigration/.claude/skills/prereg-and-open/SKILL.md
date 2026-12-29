---
name: prereg-and-open
description: Use whenever a task writes docs/prereg-*.md, draws a test sample, writes to ~/gtm-private/, or runs a make open-* target. Enforces commit-and-push before outcomes and one-time opening.
---

# Pre-register and open once

## Prereg
1. Write `docs/prereg-<name>.md`: question, data and split with seeds, metrics with definitions, bars, what a miss
   means, the exact command that will produce the result.
2. Copy bars from `docs/plans/EVALS.md` and `config/*.yaml`; they must match (`make check-prereg` diffs them, and
   it is a gate). Copy each config's bars as a fenced `yaml` block whose first line names its source, e.g.
   `# bars: config/reader.yaml bars` or `# bars: config/router.yaml explainer.bars`; the check compares values,
   not formatting, and lists config bars no prereg declares yet.
3. Commit, **push**, and record the commit hash in the prereg file's header in a second commit ("hash recorded").
4. Scorers read the prereg commit from `git log -1 --format=%h -- docs/prereg-<name>.md` and put it in every
   `RunResult`. They refuse if the working copy of the prereg differs from that commit.

## Amendments
Dated, appended at the end, never editing earlier text. An amendment after outcomes cannot change a bar or the
primary result.

## Sealed
- Sealed files live in `~/gtm-private/` only, outside the repo, so no coder or test can reach them by a repo path
  (`opencode.json` already denies `external_directory`). Never copy one into the repo.
- Every session that opens a sealed file is checked by the studio `judge-review` tool-log audit (step 2): a read of
  `~/gtm-private/` before its `make open-*` target fails the task.
- `make open-<name>` checks the prereg commit is pushed (`git branch -r --contains`), runs once, writes
  `~/gtm-private/.opened-<name>` with the time and result hash, and refuses if that file exists.
- No test, notebook or log may read `~/gtm-private/`; a pytest fixture fails any test that opens a path under it.
- Method source: studio `pre-registration` skill; this file adds only the project paths.
