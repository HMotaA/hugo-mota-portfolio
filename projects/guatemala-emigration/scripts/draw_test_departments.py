"""Draw the 4 locked test departments under docs/rule-test-lock.md (stratified, seeded)."""

import csv
import json
import random
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
SRC = HERE / "data/ine2002/cuadro_16_hogares_con_emigrante_1992_2002_departamentos.csv"
OUT = HERE / "config/test_departments.json"
SEED = 20261208


DEPARTMENTS = 22


def split(rate: dict[str, float], size: dict[str, int], m_rate: float, m_size: float) -> dict[str, list[str]]:
    """Return the four strata, each sorted by name; raise unless they hold every department once."""
    strata: dict[str, list[str]] = {f"{r}_rate_{s}": [] for r in ("high", "low") for s in ("large", "small")}
    for d in sorted(rate):
        strata[f"{'high' if rate[d] > m_rate else 'low'}_rate_{'large' if size[d] > m_size else 'small'}"].append(d)
    held = sum(len(v) for v in strata.values())
    if held != DEPARTMENTS:
        raise ValueError(f"the strata hold {held} departments, not {DEPARTMENTS}")
    return strata


def main() -> int:
    """Read the 22 departments, build the four strata, draw one per stratum, write the lock file."""
    with SRC.open(encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    rate = {r["departamento"]: float(r["tasa_hogares_con_emigrante_pct"]) for r in rows}
    size = {r["departamento"]: int(r["total_hogares_C2"]) for r in rows}
    m_rate, m_size = statistics.median(rate.values()), statistics.median(size.values())
    members = split(rate, size, m_rate, m_size)
    rng = random.Random(SEED)
    test = [rng.choice(stratum) for stratum in members.values()]
    OUT.write_text(json.dumps({
        "rule": "docs/rule-test-lock.md", "seed": SEED, "python": sys.version.split()[0],
        "median_rate_pct": m_rate, "median_households": m_size,
        "strata": members, "test_departments": test,
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("strata sizes:", {k: len(v) for k, v in members.items()})
    print("test departments:", test)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
