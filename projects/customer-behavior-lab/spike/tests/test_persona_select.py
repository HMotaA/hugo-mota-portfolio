"""B-056: chapter 3's four customers per type, by the rule fixed before any recorded answer was read (M5 plan, §5)."""

import gzip
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from spike.src.persona import select as S


def pool(n: int, start: int = 100) -> pd.DataFrame:
    """n candidates: membership falls with the id, estimates spread evenly from 0.01 to 0.01 * n."""
    ids = np.arange(start, start + n)
    return pd.DataFrame({"customer_id": ids, "membership": np.linspace(0.99, 0.5, n),
                         "estimate": np.linspace(0.01, 0.01 * n, n)})


def test_the_rule_constants() -> None:
    assert (S.GROUP, S.POOL, S.PERCENTILES) == ("2008-09", 40, (12.5, 37.5, 62.5, 87.5))


def test_pick_four_takes_the_nearest_to_each_percentile_of_the_most_typical() -> None:
    candidates = pool(60)  # the 40 most typical are ids 100-139, estimates 0.01-0.40
    targets = np.percentile(np.linspace(0.01, 0.40, 40), S.PERCENTILES)
    expected = [100 + int(np.argmin(np.abs(np.linspace(0.01, 0.40, 40) - t))) for t in targets]
    assert S.pick_four(candidates) == expected
    assert all(c < 140 for c in S.pick_four(candidates))


def test_pick_four_breaks_membership_ties_by_lower_id() -> None:
    candidates = pd.DataFrame({"customer_id": [9, 3, 7, 5, 1], "membership": [0.9] * 5,
                               "estimate": [0.1, 0.2, 0.3, 0.4, 0.5]})
    with_pool_of_four = candidates
    original = S.POOL
    try:
        S.POOL = 4  # ids 1, 3, 5, 7 are the most typical on a tie; 9 is dropped
        assert 9 not in S.pick_four(with_pool_of_four)
    finally:
        S.POOL = original


def test_pick_four_breaks_distance_ties_by_lower_id_and_never_repeats() -> None:
    candidates = pd.DataFrame({"customer_id": [8, 4, 6, 2], "membership": [0.9, 0.8, 0.7, 0.6],
                               "estimate": [0.5, 0.5, 0.5, 0.5]})
    assert S.pick_four(candidates) == [2, 4, 6, 8]


def test_pick_four_needs_four_candidates() -> None:
    with pytest.raises(ValueError):
        S.pick_four(pool(3))


def test_candidates_drop_pilot_customers_and_unrecorded_ones() -> None:
    memberships = pd.DataFrame({"customer_id": [1, 2, 3, 4],
                                "type_00": [0.9, 0.1, 0.8, 0.2], "type_01": [0.1, 0.9, 0.2, 0.8]})
    estimates = pd.DataFrame({"customer_id": [1, 2, 3, 4], "p_yes": [0.1, 0.2, 0.3, 0.4]})
    table = S.candidates(memberships, estimates, recorded=[1, 2, 3], used={3})
    assert table["customer_id"].tolist() == [1, 2]
    assert table["type"].tolist() == [1, 2]
    assert table["membership"].tolist() == [0.9, 0.9]
    assert table["estimate"].tolist() == [0.1, 0.2]


def test_recorded_customers_reads_only_the_2008_09_group(tmp_path: Path) -> None:
    path = tmp_path / "decisions.jsonl.gz"
    rows = [{"group": "2008-09", "customer": 5}, {"group": "2010", "customer": 7}, {"group": "2008-09", "customer": 2},
            {"group": "2008-09", "customer": 5}]
    with gzip.open(path, "wt") as out:
        out.write("\n".join(json.dumps(r) for r in rows) + "\n")
    assert S.recorded_customers(path) == [2, 5]


def test_pilot_customers_reads_every_results_and_part_b_file(tmp_path: Path) -> None:
    (tmp_path / "v1").mkdir()
    (tmp_path / "v7").mkdir()
    (tmp_path / "v1" / "results.jsonl").write_text('{"customer": 1}\n{"customer": 2}\n\n')
    (tmp_path / "v7" / "part_b.jsonl").write_text('{"customer": 3}\n')
    (tmp_path / "v7" / "other.jsonl").write_text('{"customer": 99}\n')
    assert S.pilot_customers(S.pilot_files(tmp_path)) == {1, 2, 3}


@pytest.fixture(scope="module")
def selection() -> dict[int, list[int]]:
    return S.load_selection()


def test_the_committed_selection(selection: dict[int, list[int]]) -> None:
    """Pinned: the selection from the committed files. If an input file changes, this fails on purpose."""
    assert selection == {
        1: [1779, 2619, 19028, 24132], 2: [3507, 3739, 34072, 26655], 3: [8882, 1998, 19806, 17812],
        4: [4967, 22725, 22661, 19414], 5: [4122, 4875, 29740, 34546], 6: [22675, 24461, 16536, 25981],
        7: [26187, 20588, 18418, 23900], 8: [7244, 28315, 29019, 37540], 9: [8951, 20354, 37425, 38007],
        10: [30307, 38912, 38750, 37367],
    }


def test_the_selection_never_uses_a_pilot_customer(selection: dict[int, list[int]]) -> None:
    used = S.pilot_customers(S.pilot_files())
    assert len(used) > 200
    assert not used & {c for four in selection.values() for c in four}


def test_the_selection_is_recorded_2008_09_customers_of_their_type(selection: dict[int, list[int]]) -> None:
    recorded = set(S.recorded_customers())
    memberships = pd.read_csv(S.MEMBERSHIPS).set_index("customer_id")
    estimates = pd.read_csv(S.ESTIMATES).set_index("customer_id")["p_yes"]
    for t, four in selection.items():
        assert len(set(four)) == 4 and set(four) <= recorded
        assert all(int(memberships.loc[c].filter(like="type_").to_numpy().argmax()) + 1 == t for c in four)
        assert [estimates[c] for c in four] == sorted(estimates[c] for c in four)
