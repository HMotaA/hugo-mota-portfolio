"""Added after an independent review (RULE.md, amendment): comparisons between types inside each department (RULE.md).

Run from the project root, after homes.py: .venv/bin/python docs/checks/part3-lean/inside.py SCRATCH
Types kept as published. Writes inside.json: how many of the 18 departments show each comparison, never which.
Also the internet gap as odds, and the gap in earlier emigration with the municipal types kept.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

import json

import numpy as np
import pandas as pd

sys.path[:0] = [".", str(Path(__file__).parent)]
import homes
from lean import Jack, jackknife

from src.predict_base import EARLIER

HERE = Path(__file__).parent


def rates(h: homes.Homes, top: str, base: str) -> np.ndarray:
    """Return top / base by department and published type."""
    member = np.eye(homes.K)[homes.published_types()]
    out: np.ndarray = (h.sums[top] @ member) / (h.sums[base] @ member)
    return out


def rural(h: homes.Homes) -> np.ndarray:
    """Return each type's rural share by department."""
    member = np.eye(homes.K)[homes.published_types()]
    is_rural = (homes.ht.X[:, 0] == 1).astype(float)
    out: np.ndarray = ((h.sums["n"] * is_rural) @ member) / (h.sums["n"] @ member)
    return out


def counts(h: homes.Homes) -> dict[str, int]:
    """Count the departments where each comparison is true against both other types."""
    share, internet = rates(h, "e", "n"), rates(h, "internet", "internet_base")
    money, school, country = rates(h, "remesas", "remesas_base"), rates(h, "sec", "n"), rural(h)
    return {
        "type_2_highest_share": int((share[:, 1] > np.maximum(share[:, 0], share[:, 2])).sum()),
        "type_3_least_internet": int((internet[:, 2] < internet[:, :2].min(axis=1)).sum()),
        "type_3_most_remittances": int((money[:, 2] > money[:, :2].max(axis=1)).sum()),
        "type_3_least_secondary": int((school[:, 2] < school[:, :2].min(axis=1)).sum()),
        "type_3_most_rural": int((country[:, 2] > country[:, :2].max(axis=1)).sum()),
    }


def internet_odds(h: homes.Homes) -> Jack:
    """Return the log odds ratio of internet, type 3 against the nearer type, with its jackknife."""
    member = np.eye(homes.K)[homes.published_types()]
    yes, base = h.sums["internet"] @ member, h.sums["internet_base"] @ member

    def of(y: np.ndarray, b: np.ndarray) -> float:
        z = np.log(y / (b - y))
        return float(z[2] - z[:2].min())

    left = [of(yes.sum(axis=0) - yes[i], base.sum(axis=0) - base[i]) for i in range(len(yes))]
    return jackknife(of(yes.sum(axis=0), base.sum(axis=0)), np.array(left))


def earlier_kept() -> tuple[Jack, int]:
    """Return the gap in earlier emigration, published municipal types kept, and the deletions under 1 point."""
    data = pd.read_csv("data/derived/dataset_dev.csv")
    kind = pd.read_csv("reports/tipos_municipios/asignacion.csv").set_index("muni_2002")["tipo"]
    data = data.assign(tipo=data["muni_2002"].map(kind))

    def of(d: pd.DataFrame) -> float:
        m = d.groupby("tipo")[EARLIER].mean()
        return float(m[2] - m[1])

    left = np.array([of(data[data["departamento"] != d]) for d in sorted(data["departamento"].unique())])
    return jackknife(of(data), left), int((abs(left) < 1).sum())


def main() -> None:
    """Write inside.json."""
    table = pd.read_parquet(Path(sys.argv[1]).expanduser() / "homes.parquet")
    both = {name: homes.Homes(table, v) for name, v in (("main", "reb"), ("no_add_back", "stay"))}
    odds = internet_odds(both["main"])
    gap, under = earlier_kept()
    out = {
        "departments": len(both["main"].codes),
        **{name: counts(h) for name, h in both.items()},
        "internet_odds_ratio": [round(float(np.exp(v)), 2) for v in (odds.full, odds.low, odds.high)],
        "earlier_gap_types_kept": [round(v, 4) for v in (gap.full, gap.low, gap.high)],
        "earlier_gap_types_kept_under_1_point": under,
    }
    (HERE / "inside.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    sys.stdout.write(json.dumps(out, indent=1) + "\n")


if __name__ == "__main__":
    main()
