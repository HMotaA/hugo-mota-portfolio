"""Who wrote the code: the pages' sentences follow the recorded count, and the count splits lines as it says."""

import importlib.util
import re
from pathlib import Path

import pandas as pd

from src import log_stats

HERE = Path("docs/checks/code-authorship")
LINES = pd.read_csv(HERE / "lines.csv").set_index("scope")
MAIN = LINES.loc[["src", "site"]].sum()


def words(name: str) -> str:
    """Return a file's text on one line."""
    return " ".join(Path(name).read_text(encoding="utf-8").split())


def test_qwen_wrote_most_of_the_main_code_but_not_most_of_the_project() -> None:
    brief, total = MAIN["before_brief"] + MAIN["since_brief"], MAIN["before"] + MAIN["since"]
    everything = LINES["before"].sum() + LINES["since"].sum()
    assert brief / total > 0.5 > brief / everything  # "most of the main code", never "most of the code"
    page = words(f"{HERE}/README.md")
    assert f"{100 * brief / total:.0f}% of today's lines, {brief:,} of {total:,}" in page
    assert f"before 26 December, {100 * MAIN['before_brief'] / MAIN['before']:.0f}%." in page
    assert f"at most {100 * brief / everything:.0f}%, {brief:,} of {everything:,}" in page
    for scope, name in (
        ("src", "`src/`"),
        ("site", "the site"),
        ("scripts", "`scripts/`"),
        ("docs/checks", "`docs/checks/`"),
    ):
        cells = " | ".join(f"{n:,}" for n in LINES.loc[scope])
        assert re.search(rf"\| {re.escape(name)}[^|]*\| {re.escape(cells)} \|", page), scope


def test_both_pages_say_until_when_and_who_since() -> None:
    for name in ("docs/how-the-coder-was-judged.md", "site/src/limits/Limits.tsx"):
        text = words(name)
        assert "wrote most of the study's main code" in text
        assert "until 26 December 2026" in text
        assert "has written all new code since, including most of the check scripts" in text
        assert not re.search(r"[Mm]ost of (this project's|the) code", text)
    checks = LINES.loc[["scripts", "docs/checks"]]
    assert checks["since"].sum() > checks["before"].sum()  # "most of the check scripts"


def test_the_last_brief_is_the_one_the_page_names() -> None:
    """A later brief would make "all new code since" wrong."""
    log = log_stats.entries(Path("briefs/LOG.md").read_text(encoding="utf-8"))
    last = max(int(e["id"][2:5]) for e in log)
    assert f"Its last brief is B-{last}," in words(f"{HERE}/README.md").replace("**", "")


def test_the_count_splits_by_time_and_by_brief() -> None:
    spec = importlib.util.spec_from_file_location("authorship_count", HERE / "count.py")
    assert spec is not None
    assert spec.loader is not None
    count = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(count)
    lines = [("src", "a", count.SINCE - 1), ("src", "b", count.SINCE), ("src", "b", count.SINCE), ("site", "a", 0)]
    out = count.tally(lines, {"a": "feat: x (B-001)", "b": "fix: AB-0012 is no brief"}).set_index("scope")
    assert out.loc["src"].tolist() == [1, 1, 2, 0]
    assert out.loc["site"].tolist() == [1, 1, 0, 0]
    assert out.loc["scripts"].tolist() == [0, 0, 0, 0]
