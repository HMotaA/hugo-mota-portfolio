# Cold audit of the AI assistant

Two reviewers read this card and its results document cold, with no part in writing them:

1. **A fresh Claude subagent** (2026-12-25), which could open the files and recomputed the numbers with its own code.
   It is the author's own model family, so by the `ds-audit` skill it does not count as the cold audit by itself.
2. **Gemma** (`google/gemma-4-31b-qat`, run locally, 2026-12-26), another family and lab than the author (Claude) and
   the coder (Qwen). It read only the results document and this card, through `goldfish_review.py` with the
   data-claims lens. It passed the tool's canary first: it found a planted wrong number and left a clean text alone.
   It cannot open files, so it checks whether the text agrees with itself, not whether the numbers are right.

## Claude: findings and what was done

1. Major: the open fail on A3 said no log exists. There is one, a marker file outside the repository, which the
   checker cannot read. Fixed; Hugo still has to compare it with the result.
2. Major: the results document named neither open fail. Fixed.
3. Major: it softened the worst errors. Three numeric answers used all their tool calls and were given without the
   right figure, with citations that passed. Fixed.
4. Minor: the check for hidden municipalities rests on the rows that name a municipality, not on all 744. Fixed.
5. Minor: some figures are not in the two files the text cited. Their source is now named.

**Recomputed and matched:** the seven metrics, the five intervals, the split of question kinds, the split of missed
definitions and its test (p = 0.161), and that only the prompt changed between the rule and the sealed run.

**Not checked:** what needs the sealed key; the marker file; whether any session read the sealed questions early.

## Gemma: findings and what was done

None.
