"""The published rate tables agree with themselves, and reports/SHA256SUMS names every file of reports/.

The hashes are checked by a line of .gates. After a rerun that is meant to change a table, write them again:
cd reports && git ls-files . | grep -v '^SHA256SUMS$' | LC_ALL=C sort | xargs shasum -a 256 > SHA256SUMS
"""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

REPORTS = Path(__file__).resolve().parents[1] / "reports"
CROSSINGS = sorted(p for p in REPORTS.rglob("*cruce_*.csv") if " 2." not in p.name)
OWN_RATE = {"eventos", "persona_anios", "tasa_observada"}
# The low end, the modelled rate and the high end; the imputed run gives the lowest and highest of its draws.
RANGES = (["ic_inf", "p_modelo", "ic_sup"], ["p_modelo_min", "p_modelo_media", "p_modelo_max"])


def wrong_rates(t: pd.DataFrame) -> int:
    """Count the shown groups whose observed rate is not their departures over their person-years."""
    t = t.dropna(subset=sorted(OWN_RATE))
    assert len(t), "no group read"
    return int((~np.isclose(t["tasa_observada"], t["eventos"] / t["persona_anios"], rtol=1e-9, atol=0)).sum())


def outside(t: pd.DataFrame, names: list[str]) -> int:
    """Count the shown groups whose modelled rate is not between its own low and high ends."""
    t = t.dropna(subset=names)
    assert len(t), "no group read"
    low, rate, high = (t[n] for n in names)
    return int((~((low <= rate) & (rate <= high))).sum())


def test_every_crossing_is_checked() -> None:
    """Each table has a rate of its own or a rate with two ends."""
    columns = [set(pd.read_csv(p, nrows=1).columns) for p in CROSSINGS]
    kinds = [(c >= OWN_RATE, c >= set(RANGES[0]), c >= set(RANGES[1])) for c in columns]
    assert [sum(k) for k in zip(*kinds, strict=True)] == [22, 16, 8]
    assert [p.name for p, k in zip(CROSSINGS, kinds, strict=True) if not any(k)] == []
    assert len(CROSSINGS) == 30


@pytest.mark.parametrize("path", CROSSINGS, ids=lambda p: p.relative_to(REPORTS).as_posix())
def test_a_rate_table_agrees_with_itself(path: Path) -> None:
    t = pd.read_csv(path)
    if set(t.columns) >= OWN_RATE:
        assert wrong_rates(t) == 0
    for names in RANGES:
        if set(t.columns) >= set(names):
            assert outside(t, names) == 0


def test_a_wrong_rate_is_noticed() -> None:
    """Rates 7% too high passed every check before 2026-12-30."""
    t = pd.read_csv(REPORTS / "probabilidades/cruce_2.csv")
    shown = len(t.dropna(subset=sorted(OWN_RATE)))
    assert wrong_rates(t.assign(tasa_observada=1.07 * t["tasa_observada"])) == shown
    assert outside(t.assign(p_modelo=1.01 * t["ic_sup"]), RANGES[0]) == len(t.dropna(subset=RANGES[0]))


def test_the_hash_list_names_every_file() -> None:
    """A new table without a hash would never be compared."""
    lines = (REPORTS / "SHA256SUMS").read_text(encoding="utf-8").splitlines()
    named = [line.split("  ", 1)[1] for line in lines]
    there = [p.relative_to(REPORTS).as_posix() for p in REPORTS.rglob("*") if p.is_file()]
    kept = {n for n in there if n != "SHA256SUMS" and " 2." not in n and not n.endswith(".DS_Store")}
    assert len(named) == len(set(named))
    assert set(named) == kept
