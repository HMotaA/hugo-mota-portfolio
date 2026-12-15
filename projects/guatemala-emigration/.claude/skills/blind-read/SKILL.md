---
name: blind-read
description: Use when Claude must act as one of the evaluated readers (T-110, T-114, T-304, the Claude tier of the desk). Produces blind reads of cell crops by a subagent that never sees values, other readers or the key.
---

# Blind read

## Sheets
1. `python -m src.blind_sheets make --set <hard|representative|desk> --batch 24` writes
   `data/eval/sheets/<set>-NNN.png` (24 numbered crops at 4.4 scale, 4 × 6 grid, shuffled by seed, no page or cell
   ids) and a key `~/gtm-private/sheet-keys/<set>-NNN.key.json` (number → cell id), outside the repo.
   About 10% of crops on every sheet are decoys (studio `scan-to-verified-table`).
2. The key is outside the repo and the subagent is told not to read it; you (the orchestrator) never open a key before
   the answers for that sheet are hashed.

## Read
For each sheet, start a subagent with only this instruction and the sheet image path:
> Read every numbered cell in this image. Each shows one printed number from a statistics table. Write one line per
> cell: `<number>\t<digits exactly as printed, commas kept>`, or `<number>\t?` if you cannot read it. Do not guess
> from context. Do not open any other file.

Save its output verbatim to `data/eval/reads/claude/<set>-NNN.tsv`; write `shasum -a 256` of it to `<set>-NNN.sha256`; commit.

## Join
Only after the hash commit: join answers to the key, convert to `cell_read` rows (`reader: claude_blind`,
`confidence: null`, `seconds`: subagent wall time / cells).

## Mismatch review (T-114)
A second fresh subagent, never the reader, reviews mismatches. Label every verdict "not independent of the Claude
reader" (same model family).

## Never
- Never show a subagent values, other readers' answers, the page, the row or the column header.
- Never correct a Claude read after seeing the key.
