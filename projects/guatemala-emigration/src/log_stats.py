"""Counts from the coder log `briefs/LOG.md`: entries, recorded outcomes, time-limit hits and run times (M5 T-503)."""

import json
import re
import statistics
import sys
from pathlib import Path
from typing import Any

from src.cli import arguments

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
    (log_md,) = arguments(argv, "log_md")
    text = Path(log_md).read_text(encoding="utf-8")
    print(json.dumps(summary(entries(text)), sort_keys=True))  # noqa: T201 - one result line
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
