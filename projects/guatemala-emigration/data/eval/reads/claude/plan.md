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

## Amendment 1 — 2026-12-18, during the run (no key joined, no answer compared with anything)

**What happened.** On the first 10 sheets (hard-001 to hard-010), 5 readers zoomed into their sheet with image
tools in the session's shared scratch folder and used 4 to 9 tool calls, so they fail the 2-call rule above. Two of
them (hard-001 and hard-003) wrote zoom files with the same names at the same moment: the hard-001 reader saw another
sheet's crops once and says it ignored them, and the hard-003 reader may have read hard-001's crops. No reader opened a
key, another reader's answers or any data file. The orchestrator has not read any answer file. Hugo chose this change
on 2026-12-18 ("Fix and continue all").

**Change.** (1) Each reader gets its own empty folder, `<scratchpad>/br/<sheet>/`, made before it starts. Two lines are
added to the fixed instruction: "You may make enlarged or cropped copies of this one image, only inside <folder>, to
read it better. Do not open, list or search any other file or folder." (2) The 2-call rule is replaced: a sheet counts
as blind when every file path its reader's tool log names (file tools and shell commands) is its own sheet, its own
folder or its own answer file, and it used no search or listing tool; `scripts/blind_log_check.py` decides this from
the logs, and its verdicts go in `tool_uses.tsv`. (3) The 5 sheets that failed the old rule (hard-001, hard-003,
hard-005, hard-009, hard-010) are read once more by fresh readers into `<sheet>.r2.tsv`, hashed and committed like the
first answers. The first answers stay, unedited, and are reported beside the second ones; the second answers are the
scored ones for those 5 sheets. The 5 sheets that passed the old rule are kept as they are. (4) Then the other 278
sheets are read under the new instruction. Everything else in this plan stays the same.

**Disclosed.** No answer has been scored or joined to a key, and the orchestrator has not seen any answer, so the
change cannot be fitted to results. The cost is about 80,000 tokens per sheet, about 22 million in all.

## Amendment 2 — 2026-12-18, during the run (no key joined, no answer seen)

**What happened.** The first version of `scripts/blind_log_check.py` failed any `ls`. Two second-round readers
(hard-001.r2 and hard-010.r2) ran a bare `ls` after `cd` into their own folder, to see their own zoom files. The
instruction forbids listing "any other file or folder", so listing one's own folder is allowed by its words, and it
shows nothing but the reader's own copies of its own sheet.

**Change.** The checker allows a bare `ls` (no argument) that follows a `cd` into the reader's own folder, with no
later `cd` or `pushd` in that command. Every other listing or search still fails. Tests: a bare `ls` with no `cd`,
`ls ..`, `ls -R /`, a `cd` into a look-alike folder and a `cd ..` before `ls` all fail.

**Disclosed.** Made before any answer file was opened by the orchestrator or joined to a key. With it, both
readers count; without it, they would not, and their sheets would have no scored Claude read (the plan allows one
re-read only).

## Amendment 3 — 2026-12-18, during the run (no key joined, no answer compared with anything)

**What happened.** The log checker marked representative-078 not blind ("lists or searches files"). Its reader
ran `D=<its own folder>; mkdir -p $D; cd $D; ...; ls`: a bare `ls` in its own folder, which Amendment 2 allows,
but the checker matched `cd` only against the folder written out, not through a shell variable. Separately,
representative-058 is not blind: its reader ran `cd` into the scratchpad's parent folder (it then wrote only
into its own folder by relative path). That verdict stands; this amendment does not change it.
**Change.** The checker first replaces `$NAME` and `${NAME}` with the value of a plain `NAME=value` assignment made
in the same command (`expand_vars`), then applies the same rules as before. This can only make a check see more
paths, never fewer. New tests plant a variable that points to a look-alike folder, to another sheet's folder, to
the private keys, and a `cd ..` after the variable; all fail. A reader that uses a variable for its own folder
passes. The checker was re-run over all 84 registered sheets: representative-078 is now blind; representative-058
is the only registered sheet not blind. The committed first verdicts stay in blind_check.tsv; the re-check is
appended as `representative-078.recheck`.
**Disclosed.** Decided after the checker's verdict on representative-078 was seen, and before any key was joined.
To find the cause the orchestrator printed only the reader's command fragments around `ls`, never its answers.
For representative-058 the orchestrator printed the reader's commands before this filter existed and so saw that
sheet's 24 answers, after they were hashed and committed (8d90295); no key was opened and nothing was edited.
Representative-058 is not blind in any case, so its answers are not scored as Claude reads.

## Amendment 4 — 2026-12-18, during the run (no key joined, no answer compared with anything)

**What happened.** The log checker marked columns_test-071 not blind ("Bash names ~", twice). Seen from path tokens
only: its reader's Python crop code had a comment `# col1 ~ x 600-860`, using `~` to mean "about". Every file it
read or wrote was its own sheet, its own folder or its own answer file. The checker counted any `~` as the home
folder. Hugo approved this amendment on 2026-12-18, before any key was joined.

**Change.** A `~` counts as the home folder when it starts a path (`~/x`, `~user`), comments included, or when it is
a bare argument (`cd ~`, `echo ~`). A bare `~` is ignored only inside a `#` comment whose rest of line holds no `;`,
`&`, `|`, backtick or `$(`, so no shell command can hide behind the comment. Every other rule stays the same. New tests:
10 plants fail (`~/` paths, `cd ~`, `~user`, `echo ~`, a `~/` path inside a comment, and a bare `~` in a comment
followed by `;`, `|`, a backtick or `$(`); 3 look-alikes pass (`~` meaning "about" in a comment, and Python's `~`
operator inside brackets). The old checker fails the 3 look-alikes; removing the new check lets all 10 plants through.
The checker was re-run over all 283 registered readers: columns_test-071 is now blind, and no other verdict changed.
The 5 other non-blind sheets (representative-058, representative-083, columns_test-002, columns_validation-003,
columns_validation-005; each reader ran `cd` into the scratchpad's parent folder) stay not blind. The re-check is
appended to blind_check.tsv as `columns_test-071.recheck`; the first verdict stays.

**Disclosed.** Decided after the checker's verdict on columns_test-071 was seen and before any key was joined. This
amendment narrows what the checker catches, so it was held for Hugo's word rather than applied by the orchestrator.
The orchestrator saw only command path tokens from that reader's log, never its answers.

## Amendment 5 — 2026-12-18, after the join (descriptive only; no score changes)

**What happened.** The answers were joined to the keys at 710ec57 + `scripts/m1_join_claude.py` (no value was
compared with any truth). The recorded-ai-run record (run.json) needs a rerun-agreement measure of at least 20
records, and this plan had none.

**Change.** A repeat sample of 20 blind sheets, drawn from the 283 blind sheets sorted by name with
`numpy.random.default_rng(20261219).choice(sheets, 20, replace=False)`: columns_test-006, 016, 032, 058, 080;
columns_validation-007, 008, 014, 040, 046, 053, 083; representative-012, 020, 034, 045, 049, 097, 100, 115. Each is
read once more by a fresh subagent under the same fixed instruction, into `repeat/<sheet>.tsv` (its own folder
`<scratchpad>/br/repeat-<sheet>/`), hashed and committed before it is compared with anything. The comparison is with
the first answers only (share of crops with identical text), never with a truth. Repeat answers are never scored and
never replace a first answer; a repeat reader that is not blind is listed and left out of the share.

**Disclosed.** Decided after the join, so it is labelled descriptive. The draw was computed before this amendment was
committed; it uses only the list of blind sheet names, no answer.
