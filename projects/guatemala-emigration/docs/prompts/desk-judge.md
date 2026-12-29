# Blind judge of desk explanations (M3, docs/prereg-desk.md D3)

The judge is a fresh Claude Opus subagent of a Claude Code session on Hugo's plan, with no other context. It never
sees published values, page context or other cells' readings. It works in two passes; pass B starts only after pass A
is committed and pushed.

Causes (definitions as in `config/desk_explain_prompt.txt`): edge_cut, merged_ink, faint_ink, broken_stroke, smudge,
tilt_row_shift, separator, neighbour_bleed, unclear.

**Pass A (blind).** The subagent gets the list of drawn cells and their crop paths (`data/cells/crops/<crop>`) and
nothing else. For every cell it opens only the crop and writes its own cause. Output:
`data/eval/judge/blind_causes.jsonl`, one line per cell: `{"rule_commit": "...", "cell_id": "...", "judge_cause":
"...", "inputs_sha256": "...", "prompt_sha256": "..."}`. `inputs_sha256` is the SHA-256 of the exact input list the
subagent was given (one `cell_id`, tab, `crop` line per drawn cell, sorted, joined by newlines, UTF-8, no final
newline) and `prompt_sha256` the SHA-256 of this file; the scorer recomputes both. The orchestrator commits and
pushes this file, alone, once, after the explainer's records are committed and before pass B.

**Pass B (agreement).** A second subagent call (the same protocol, fresh context) gets, per cell, the crop, the
judge's pass-A cause and the explainer's cause and note. It marks `agree` true when the explainer's cause names a
feature it can see in the crop (the same cause as pass A's, or another cause it judges also visible), or when both
say unclear; otherwise false. It may not change pass A's cause. Output, committed once:
`data/eval/judge/explanations.jsonl`, one line per cell: `{"rule_commit": "...", "cell_id": "...", "judge_cause": "<pass A's cause>", "agree": true}`.
