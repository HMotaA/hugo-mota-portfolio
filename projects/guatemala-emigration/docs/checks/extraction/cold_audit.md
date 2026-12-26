# Cold audit of the scan reading

Two reviewers read this card and its results document cold, with no part in writing them:

1. **A fresh Claude subagent** (2026-12-25), which could open the files and recomputed the numbers with its own code.
   It is the author's own model family, so by the `ds-audit` skill it does not count as the cold audit by itself.
2. **Gemma** (`google/gemma-4-31b-qat`, run locally, 2026-12-26), another family and lab than the author (Claude) and
   the coder (Qwen). It read only the results document and this card, through `goldfish_review.py` with the
   data-claims lens. It passed the tool's canary first: it found a planted wrong number and left a clean text alone.
   It cannot open files, so it checks whether the text agrees with itself, not whether the numbers are right.

## Claude: findings and what was done

1. Major: the rule's Amendment 6 said the rule never named a two-reader vote; Amendment 4 did, so H2 is a miss under
   it. Fixed by Amendment 7 and in the results document, which keeps Hugo's "not run" and says this beside it.
2. Major: row C1 was graded softer than on the assistant's card. Now a fail, listed in `docs/checks/open_fails.json`.
3. Major: this reviewer cannot close row G. Hence the second reader.
4. Minor: the card's header and row D3 were out of date. Fixed.
5. Minor: of the 41 cells that Qwen and Claude both missed, the two whose crop is whole are the one with a wrong key
   and one still open. Added.

**Recomputed and matched:** the single readers' errors, the hard set, the vote, both column sets and the weighted
errors (21,367 cells); 39 of the 41 shared misses have a crop that cuts the number, by its own look.

**Not checked:** the bootstrap interval of H2, the planted-pair rates, repeat runs and speeds (evidence read, not
rerun); whether the sheets were blind; Hugo's typed answers.

## Gemma: findings and what was done

One major: it read the hard-set difference elsewhere (vote 65, Claude 78 of 85, −15.3 points) as wrong, taking 107 as
the vote's base. **Not an error:** both counts are on the same 85 cells, and (65 − 78) / 85 is −15.3. The other 22
cells have no Claude reading that counts, so no vote. The sentence was unclear and now says this. A second read of the
edited document found no major, and 8 minors that ask to repeat a count beside a sentence; the text was left as it is.
