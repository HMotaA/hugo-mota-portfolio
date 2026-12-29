# The exact task texts given to the blind judge (M3, 2026-12-18)

Written by the orchestrator after the run, copied from its own tool calls (only the absolute folder path is shown as `<project folder>`). A protocol deviation, not an amendment: the
cause definitions below are short ones written for the judge, not the wording of `config/desk_explain_prompt.txt` that
`docs/prompts/desk-judge.md` names. The `prompt_sha256` in `blind_causes.jsonl` is the hash of the protocol file, not of
this text; `inputs_sha256` is the hash of the 4 input lines below as the orchestrator meant them, computed by the
orchestrator, not by the subagent.

## Pass A (fresh Claude Opus subagent)

```text
You are a blind judge of scanned table cells (pass A). Work only from the images named below; open nothing else in the repo (no other files, no CSVs, no docs, no other crops).

Folder: <project folder>

Each line below is a cell id, a tab, then a crop path relative to `data/cells/crops/`. Each crop is one printed number from a scanned 2002 statistical report. Open each image with the Read tool (full path = folder + "/data/cells/crops/" + crop).

A11|Quiché|1|desocupada_primera_vez	s44/p152/7a4c2ac38f8ae2550a21.png
A4|Sololá|10|esc_superior	s44/p093/c44ca1faa54577998d04.png
A8|Quiché|11|r02_minas_canteras	s44/p128/1990f72a3c9a0da65d3a.png
C2|Chimaltenango|14|actividad_economica_urbana	s44/p204/6f36f26625270b0461e2.png

Readers disagreed on each of these cells. For each, name the single visible feature of the crop most likely to make readers disagree, choosing exactly one of:
- edge_cut: the crop's edge cuts off part of a digit.
- merged_ink: two digits or strokes run together.
- faint_ink: strokes too faint or partly missing from weak printing.
- broken_stroke: a gap in a stroke makes a digit ambiguous (e.g. 1/7, 3/8, 9/4).
- smudge: a blot or stain over the digits.
- tilt_row_shift: the number is tilted or shifted so part of another row shows.
- separator: a thousands separator or dot confuses the reading.
- neighbour_bleed: ink from a neighbouring cell or ruling line shows inside the crop.
- unclear: no visible feature explains a disagreement.

Do not try to state the number's value. Reply with exactly 4 lines, one per cell, in the order above, each a tab-separated pair: cell_id<TAB>cause. Nothing else.
```

Reply (verbatim): `A11	broken_stroke`, `A4	faint_ink`, `A8	faint_ink`, `C2	faint_ink` (one per line).

## Pass B (a second fresh Claude Opus subagent, after pass A was pushed)

```text
You are a judge of explanations for scanned table cells (pass B). Open only the 4 images named below with the Read tool; open nothing else.

Folder: <project folder> ; image path = folder + "/data/cells/crops/" + crop.

Each crop is one printed number from a scanned 2002 report on which readers disagreed. An earlier judge named a cause from the crop alone (the "judge cause"). A model then gave its own cause and a note. Causes: edge_cut (crop edge cuts a digit), merged_ink (digits or strokes run together), faint_ink (strokes faint or partly missing), broken_stroke (a gap in a stroke makes a digit ambiguous), smudge (a blot over digits), tilt_row_shift (tilted or shifted so another row shows), separator (a thousands separator confuses), neighbour_bleed (ink from a neighbouring cell or rule shows), unclear (nothing visible explains it).

1. A11|Quiché|1|desocupada_primera_vez — crop s44/p152/7a4c2ac38f8ae2550a21.png — judge cause: broken_stroke — model: faint_ink, "The stroke that closes the top loop is too faint, so the digit reads as either 7 or 9."
2. A4|Sololá|10|esc_superior — crop s44/p093/c44ca1faa54577998d04.png — judge cause: faint_ink — model: faint_ink, "The strokes are faint and blurry, so the top bar is ambiguous between the answers 1 and 7."
3. A8|Quiché|11|r02_minas_canteras — crop s44/p128/1990f72a3c9a0da65d3a.png — judge cause: faint_ink — model: faint_ink, "The left side of the top loop is too faint, so the closed loop of a 9 can be read as the open top of a 7."
4. C2|Chimaltenango|14|actividad_economica_urbana — crop s44/p204/6f36f26625270b0461e2.png — judge cause: faint_ink — model: faint_ink, "The top horizontal stroke is too faint, so the digit reads as either 1 or 7."

For each cell, look at the crop and mark agree = true when the model's cause names a feature you can see in the crop (the same as the judge cause, or another cause you judge also visible), or when both say unclear; otherwise false. You may not change the judge cause. Reply with exactly 4 lines in the order above: the cell's first token (A11, A4, A8, C2), a tab, then true or false. Nothing else.
```

Reply (verbatim): `A11	true`, `A4	true`, `A8	true`, `C2	true` (one per line).
