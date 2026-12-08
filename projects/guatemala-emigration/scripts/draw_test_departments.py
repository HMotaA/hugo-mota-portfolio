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


def main() -> int:
    """Read the 22 departments, build the four strata, draw one per stratum, write the lock file."""
    rows = list(csv.DictReader(SRC.open(encoding="utf-8")))
    assert len(rows) == 22, len(rows)
    rate = {r["departamento"]: float(r["tasa_hogares_con_emigrante_pct"]) for r in rows}
    size = {r["departamento"]: int(r["total_hogares_C2"]) for r in rows}
    m_rate, m_size = statistics.median(rate.values()), statistics.median(size.values())
    strata = {
        "high_rate_large": lambda d: rate[d] > m_rate and size[d] > m_size,
        "high_rate_small": lambda d: rate[d] > m_rate and size[d] <= m_size,
        "low_rate_large": lambda d: rate[d] <= m_rate and size[d] > m_size,
        "low_rate_small": lambda d: rate[d] <= m_rate and size[d] <= m_size,
    }
    rng = random.Random(SEED)
    members, test = {}, []
    for name, rule in strata.items():
        members[name] = sorted(d for d in rate if rule(d))
        test.append(rng.choice(members[name]))
    assert sum(len(v) for v in members.values()) == 22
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
