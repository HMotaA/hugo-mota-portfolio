# Cold audit of the reconciliation desk

Two reviewers read this card and its results document cold, with no part in writing them:

1. **A fresh Claude subagent** (2026-12-25), which could open the files and recomputed the numbers with its own code.
   It is the author's own model family, so by the `ds-audit` skill it does not count as the cold audit by itself.
2. **Gemma** (`google/gemma-4-31b-qat`, run locally, 2026-12-26), another family and lab than the author (Claude) and
   the coder (Qwen). It read only the results document and this card, through `goldfish_review.py` with the
   data-claims lens. It passed the tool's canary first: it found a planted wrong number and left a clean text alone.
   It cannot open files, so it checks whether the text agrees with itself, not whether the numbers are right.

## Claude: findings and what was done

1. Minor: "a cause the blind judge could see" was wrong: the 4 of 4 comes from the second pass, which was not blind.
   The blind pass named the same cause on 3 of 4. Fixed.
2. Minor: "all three readers read every cell" is now "every cell was sent to all three readers": 67 of 3,750 have no
   recorded Claude reading.
3. Minor: row D7 can still be repaired, so its open fail says "not done yet".
4. Minor: an old changelog line said the site shows readings. Corrected with a dated entry.

**Recomputed and matched:** 76 and 80 of 120 columns, the wrong cells among accepted ones, Guatemala's columns, the
labels partly from Qwen, the explainer's times and tokens, both intervals, and the order of the commits.

**Not checked:** the 4 crops; when the blind pass was pushed (git shows only the order of commits).

## Gemma: findings and what was done

One major: the text gave a cause for the explainer's four empty answers that was never recorded. **Fixed:** it now
says the reason is not known. Its first try at this document ran out of its answer limit and was repeated with a
higher one. A second read of the edited document found nothing.
