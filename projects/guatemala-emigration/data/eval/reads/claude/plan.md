# Run plan: claude_blind (M1 T-110)

Committed before the first sheet is read, after the rule `docs/prereg-extraction.md` (6e399ed, Amendment 1 at
240bcbb). The run id is `r-` + the first 12 hex digits of SHA-256("claude_blind|claude-opus-5-5|" + the sheet
manifest's SHA-256).

## Selection
Every cell of the read list (6,891), on 288 sheets made by `python -m src.blind_sheets make`, listed in
`data/eval/sheets.jsonl` with each sheet's SHA-256: hard 10, representative 115, test columns 80, validation columns
83. A column cell that is also representative is read once, on its representative sheet. Each set's decoy pool is
dealt round-robin over its sheets (647 decoys, 2 or 3 per full sheet), then each sheet is shuffled by
`numpy.random.SeedSequence(20261218)`, one child per set in the order hard, representative, columns_test,
columns_validation. This seed is a run setting, not a prereg rule. The keys (number -> cell id, decoy flag) are in
`~/gtm-private/sheet-keys/`, outside the repo; the orchestrator does not open a key before that sheet's answers are
hashed and committed.

## Prompt and model
One fresh subagent per sheet (Claude Code general-purpose agent, model inherited from this session: claude-opus-5-5),
under the project skill `blind-read`. It gets only this instruction, with the sheet path and its own answer path:
"Read every numbered cell in this image. Each shows one printed number from a statistics table. Write one line per
cell: `<number>\t<digits exactly as printed, commas kept>`, or `<number>\t?` if you cannot read it. Do not guess from
context. Do not open any other file." It writes its lines itself to `data/eval/reads/claude/<sheet>.tsv` (a
departure from the skill, where the orchestrator saves the reply verbatim; this keeps the answers out of the
orchestrator's context before they are hashed). Its tool-use count is recorded. More than 2 tool uses (read the
sheet, write the answer) marks the sheet as not blind: it does not count and the report lists it.

## Usable answer
One line per numbered crop on the sheet, `<n>\t<text>`. A missing line or `?` is an unreadable cell: wrong for
accuracy and an abstention in the coverage curve (prereg Scorecard). Lines are never edited. The `.sha256` of every
`.tsv` is committed before any key is joined. `value` = the digits after removing ',' (and '.' or a space used as a
thousands separator), else null.

## Retry rule
No retries. A subagent that fails (error, no file, or a file with the wrong number of lines) leaves its sheet
unread, recorded in run.json. The sheet may be given once to a new fresh subagent only for a technical cause (no
file written), recorded with the cause, as the prereg Stopping rule allows.

## Hand-check criteria
Written before any answer is joined to a key. `scripts/flag_reads.py` (T-112) flags: (1) a line whose text is not
digits and commas (for example "1,2O3"); (2) a number with misplaced commas (for example "12,34"); (3) a sheet with
more than 3 `?` lines. The flagged lines are listed for Hugo, and his decisions go in `flags.csv`. A flag never
changes a value or a score.

## What this run will not support
The Claude reader shares a model family with the mismatch reviewer (T-114), so that review is "not independent of
the Claude reader". Claude supplied part of the accepted values (`lectores` with E), so it is scored on its 2,452
eligible representative cells only. Speed is session minutes per 1,000 cells, measured on subagents running in
parallel; it is not comparable with the Mac readers' seconds. Before this plan was committed, the orchestrator viewed
one sheet (representative-001) to check the layout. It passes nothing to any reader except the fixed instruction and
the two paths.
