# Who wrote the code: a rough count (2026-12-29)

**Descriptive.** Counted to correct a sentence, on two pages, that said most of this project's code was written by a local model. That was no longer true.

| Today's lines in | Written before 26 December | of them, from a commit that names a brief | Written since | of them, from a commit that names a brief |
|---|---|---|---|---|
| `src/` | 7,586 | 6,293 | 1,654 | 78 |
| the site (`site/src/`, `site/scripts/`) | 2,548 | 2,065 | 1,665 | 0 |
| `scripts/` | 4,920 | 635 | 2,912 | 57 |
| `docs/checks/` | 1,113 | 0 | 19,777 | 0 |

- **The main code (`src/` and the site):** 63% of today's lines, 8,436 of 13,453, come from commits that name a brief. Of the lines written before 26 December, 82%.
- **All four together:** at most 20%, 8,436 of 42,175, are the local model's. The model could not write in `scripts/`, `docs/` or `tests/`: `opencode.json` has refused it since the first brief. So the lines there that name a brief
  are Claude Code's work around it.
- **Its last brief is B-135,** committed at 02:06 on 26 December 2026 (`briefs/LOG.md`). The build log names Claude for the code since; no later brief is recorded.

**What this cannot say.** A commit that names a brief can hold lines that Claude wrote with it, and a line counts for whoever changed it last. Most log entries call their brief exact-code: the model typed code it was given. So "written by" does not mean "designed by": the reference
solution was Claude's. The dates of the public history from 26 December on were condensed. Tests and generated data are not counted; the site's generated colour file is.

**Method:** `git blame` at c7b57b93, author time split at midnight in Guatemala, commit subjects searched for a brief number. `count.py` writes `lines.csv`; it needs the full history.
