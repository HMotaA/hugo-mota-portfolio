"""Tests for scripts/m1_compensating.py: pooling of measured error types."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import m1_compensating as mc  # noqa: E402


def test_type_counts_pools_single_readers_on_scored_sets(tmp_path: Path) -> None:
    """Representative and hard rows of single readers are summed; vote3 and column sets are not."""
    p = tmp_path / "errors.csv"
    p.write_text(
        "# rule_commit 6e399ed\nreader,set,type,n\nqwen,representative,s:6>9,2\nclaude_blind,hard,s:6>9,3\n"
        "row_qwen,hard,dropped digit,4\nvote3,hard,s:6>9,9\nqwen,columns_test,s:6>9,7\n",
        encoding="utf-8",
    )
    assert mc.type_counts(p) == {"s:6>9": 5, "dropped digit": 4}
