# How the coder was judged

Qwen (qwen4-35b-a3b), a model run locally in LM Studio through OpenCode, wrote most of the study's main code (`src/`
and the site) until 26 December 2026. Claude Code wrote the plans, the tests, the scripts, and each task's brief and
hidden reference, and judged every Qwen result. It has written all new code since, including most of the check
scripts, and its tests ([rough count](checks/code-authorship/README.md)). No paid API was called.

## The loop for every brief

1. **Tests first, with a hidden reference.** The acceptance tests are written before the brief and must pass on a
   reference solution kept outside the repository. Bugs planted in the reference prove each test can fail.
2. **A dry run of the brief.** The brief's own commands are run against the reference before the coder sees it
   (`dry_run_brief.py`); it must exit 0.
3. **A guarded run.** `scripts/run_coder.sh` refuses a dirty repository, sets a 15-minute limit and logs every tool
   call. The coder may not edit tests, data, configuration or documents.
4. **Judging.** Tests twice, the second in a shuffled order; lint and strict typing; an audit of the tool log for
   reads or writes outside the brief (`log_audit.py`); a comparison with the reference, byte for byte for
   exact code.
5. **The gate.** Every push runs the project's gates on a clean tree.

A failed run is the brief writer's fault: its root cause and prevention go into the log and the studio skills.

## The counts

Counted by `src/log_stats.py` from `briefs/LOG.md`:

- 137 log entries for 135 brief numbers (some entries cover several briefs).
- 128 entries end accepted (126 on the first attempt and two second attempts, B-062 and B-092), 3 rejected, and 6 whose outcome
  is written in prose: B-102, refused by the dry run, never ran; B-038 was accepted on its second run after the judge
  reverted an edit outside the brief.
- 2 runs hit the 15-minute limit: one had finished its file and was accepted on judgment, one was rejected, its brief
  was fixed (the formatting command named) and the second attempt was accepted.
- Median run time 50 s over the 129 timed entries.

## Studio skills used

`coder-brief` (tests, reference, plants, dry run), `judge-review` (tests, tool-log audit, comparison, gate),
`code-audit` (the code standard), `pre-registration` (rules before results), `ds-review` and `ds-audit` (model
plans and audit cards), `data-audit`, `scan-to-verified-table`, `recorded-ai-run` and `story-audit`.
