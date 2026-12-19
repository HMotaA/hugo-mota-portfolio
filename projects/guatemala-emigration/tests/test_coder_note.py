"""The coder note (M5 T-504) stays under 400 words and its counts equal `src/log_stats.py` on the log."""

import re
from pathlib import Path

from src import log_stats as ls

NOTE = Path("docs/how-the-coder-was-judged.md").read_text(encoding="utf-8")
S = ls.summary(ls.entries(Path("briefs/LOG.md").read_text(encoding="utf-8")))


def test_under_400_words() -> None:
    assert len(re.findall(r"\S+", NOTE)) < 400


def test_counts_equal_the_log() -> None:
    o = S["outcome"]
    for phrase in (
        f"{S['entries']} log entries for {S['briefs']} brief numbers",
        f"{o.get('accepted', 0)} entries end accepted",
        f"{o.get('rejected', 0)} rejected, and {o.get('not recorded', 0)} whose outcome",
        f"{S['time_limit_hits']} runs hit the 15-minute limit",
        f"Median run time {S['median_seconds']:.0f} s over the {S['timed']} timed entries",
    ):
        assert phrase in " ".join(NOTE.split()), phrase


def test_names_the_studio_skills() -> None:
    for skill in ("coder-brief", "judge-review", "code-audit", "pre-registration"):
        assert f"`{skill}`" in NOTE
