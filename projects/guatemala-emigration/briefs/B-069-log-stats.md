# Brief B-069: counts from the coder log (exact-code brief, new file)

## Goal
Create `src/log_stats.py` with exactly the code below. The tests in `tests/test_log_stats.py` must pass.
Do not edit any test.

## Files to read (only these; everything else you need is in this brief)
- `tests/test_log_stats.py`
- **Do not read `docs/`, `data/`, `briefs/`, `sealed/`, `reports/`, `results/`, `extraction/`, `contracts/`** or any
  other file in `src/`. The tests read the coder log themselves; you do not need to open it.
- **Never run the module on the real log and never run anything in the scripts folder**; the judge does.

## Context
M5 T-503. The project's coder note says how many briefs the local coder ran, how they ended and how long they took.
This module counts them from the coder log: one entry per `## B-NNN` heading, its recorded outcome, whether it hit
the time limit, and its run time. Entries that do not record an outcome in the standard form are counted as "not
recorded", never guessed. The rule fixes every detail, so this brief gives the code itself.

## The file `src/log_stats.py` (copy exactly)
```python
"""Counts from the coder log `briefs/LOG.md`: entries, recorded outcomes, time-limit hits and run times (M5 T-503)."""

import json
import re
import statistics
import sys
from pathlib import Path
from typing import Any

HEAD = re.compile(r"^## (B-\d+[a-z]?)\b(.*)$", re.MULTILINE)
FIRST = re.compile(r"first attempt:\W*(\w+)", re.IGNORECASE)
SECONDS = re.compile(r"(\d+(?:\.\d+)?) s\b")
HEAD_OUTCOME = re.compile(r":\s*(accepted|rejected)$")
TIME_LIMIT = "exit 142"


def entries(text: str) -> list[dict[str, str]]:
    """Split the log into entries, one per `## B-NNN` heading, each with its id, heading and body text."""
    heads = list(HEAD.finditer(text))
    out = []
    for i, m in enumerate(heads):
        end = heads[i + 1].start() if i + 1 < len(heads) else len(text)
        body = text[m.end() : end]
        nxt = re.search(r"^## ", body, re.MULTILINE)
        out.append(
            {
                "id": m.group(1),
                "heading": m.group(2).strip(" :"),
                "body": body[: nxt.start()] if nxt else body,
            }
        )
    return out


def outcome(entry: dict[str, str]) -> str | None:
    """Return the word after "First attempt:", else the heading's final ": accepted|rejected", else None."""
    m = FIRST.search(" ".join(entry["body"].split()))
    if m:
        return m.group(1).lower()
    h = HEAD_OUTCOME.search(entry["heading"])
    return h.group(1) if h else None


def seconds(entry: dict[str, str]) -> float | None:
    """Return the run time in seconds from the entry's Model or Time bullet (the first "<n> s"), or None."""
    lines = " ".join(entry["body"].split()).split("- **")
    for part in lines:
        if part.startswith(("Model:", "Time:")):
            m = SECONDS.search(part)
            if m:
                return float(m.group(1))
    return None


def summary(items: list[dict[str, str]]) -> dict[str, Any]:
    """Return the counts: entries, distinct briefs, outcomes, time-limit hits, and run-time median and total."""
    words: dict[str, int] = {}
    for e in items:
        w = outcome(e) or "not recorded"
        words[w] = words.get(w, 0) + 1
    times = [t for t in (seconds(e) for e in items) if t is not None]
    return {
        "entries": len(items),
        "briefs": len({e["id"] for e in items}),
        "outcome": dict(sorted(words.items())),
        "time_limit_hits": sum(TIME_LIMIT in e["body"] for e in items),
        "timed": len(times),
        "median_seconds": statistics.median(times) if times else None,
        "total_seconds": sum(times),
    }


def main(argv: list[str]) -> int:
    """CLI: log_md; print the summary as one JSON line."""
    text = Path(argv[0]).read_text(encoding="utf-8")
    print(json.dumps(summary(entries(text)), sort_keys=True))  # noqa: T201 - one result line
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
```

## Known pitfalls
- Keep the regular expressions exactly as written, including the raw-string prefixes.
- Keep the `# noqa: T201 - one result line` comment as written.

## How to work
- Create the file with the write tool, then run the checks. Run commands from the current folder; don't `cd`. Keep
  your reasoning short.
- Fix any formatting with exactly this command: `.venv/bin/python -m ruff format src/log_stats.py`. Never create a
  test or probe file anywhere, in the repo, in `/tmp` or elsewhere.

## Rules
- Only create `src/log_stats.py`; no other file, inside or outside the repo.
- Do not edit any test.
- Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `.venv/bin/python -m ruff format --check src/log_stats.py && .venv/bin/python -m ruff check src/log_stats.py tests/test_log_stats.py && .venv/bin/python -m mypy src/log_stats.py && .venv/bin/python -m pytest -q tests/test_log_stats.py tests/test_src_hygiene.py`
