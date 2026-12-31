"""The rules of Parts 2 and 4 stay as they were committed, and a data folder holds only files with a checksum.

Both rules have an older layout that `rule_check.py` cannot read, so .gates has no line for them. The text up to the
first amendment is pinned by its SHA-256; it equals the text of the rule's first commit. Amendments come after it.
"""

import hashlib
import subprocess
from pathlib import Path

import pytest
from tracked_tables import GIT

RULES = {  # rule -> the title of its first amendment, and the SHA-256 of what stands before it
    "docs/prereg-part2.md": (
        "\n## Amendment 1 ",
        "4da457a7b825a4227fb449cc3641ce65acd55b8c1901f40c2a0b2e1185024f47",
    ),
    "docs/prereg-part4.md": (
        "\n## 10. Amendment 1 ",
        "0c2ce4ad29238f76e3218f485c7b74cc86fcb59e9ef9b7cce4ac8408050a3647",
    ),
}
WITHOUT_A_SUM = {"README.md", "SHA256SUMS", "LICENSES.md"}
FOLDERS = ["data/derived", "data/crosswalk", "data/geo", "data/ine2002"]


def is_as_committed(name: str, text: str) -> bool:
    """Return whether the rule's text before its first amendment is the pinned one."""
    title, pinned = RULES[name]
    before, found, _ = text.partition(title)
    return bool(found) and hashlib.sha256(before.rstrip().encode()).hexdigest() == pinned


def without_a_sum(files: set[str], sums: str) -> set[str]:
    """Return the files of a folder that its SHA256SUMS does not list."""
    return files - WITHOUT_A_SUM - {line.split(maxsplit=1)[1].lstrip("*") for line in sums.splitlines() if line}


@pytest.mark.parametrize("name", sorted(RULES))
def test_the_rule_is_as_committed(name: str) -> None:
    assert is_as_committed(name, Path(name).read_text(encoding="utf-8"))


@pytest.mark.parametrize(
    ("name", "old", "new"),
    [
        ("docs/prereg-part2.md", "Holm", "Holms"),
        ("docs/prereg-part4.md", "≥ 10", "≥ 5"),
        ("docs/prereg-part4.md", "\n## 10. Amendment 1 ", "\n## 10. Note "),
    ],
)
def test_an_edited_rule_fails(name: str, old: str, new: str) -> None:
    text = Path(name).read_text(encoding="utf-8")
    assert old in text.partition("(2026-12-14)")[0]
    assert not is_as_committed(name, text.replace(old, new, 1))


@pytest.mark.parametrize("name", sorted(RULES))
def test_a_new_amendment_passes(name: str) -> None:
    text = Path(name).read_text(encoding="utf-8")
    assert is_as_committed(name, text + "\n## Amendment 9 (2027-01-01)\n\nPlanted.\n")


@pytest.mark.parametrize("folder", FOLDERS)
def test_every_data_file_has_a_checksum(folder: str) -> None:
    """`shasum -c` reads the listed files only: a file nobody listed went unseen."""
    command = [GIT, "ls-files", "--cached", "--others", "--exclude-standard", "."]
    listed = subprocess.run(command, cwd=folder, capture_output=True, text=True, check=True).stdout  # noqa: S603 - fixed arguments
    files = set(listed.splitlines())
    assert "SHA256SUMS" in files
    assert without_a_sum(files, (Path(folder) / "SHA256SUMS").read_text(encoding="utf-8")) == set()


def test_an_unlisted_file_fails() -> None:
    sums = f"{'0' * 64}  a.csv\n{'0' * 64} *sub/b.csv\n"
    assert without_a_sum({"a.csv", "sub/b.csv", "README.md", "SHA256SUMS"}, sums) == set()
    assert without_a_sum({"a.csv", "extra.csv", "SHA256SUMS"}, sums) == {"extra.csv"}
