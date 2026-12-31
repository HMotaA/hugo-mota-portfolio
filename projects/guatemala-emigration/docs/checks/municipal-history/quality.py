"""What the census itself says about uneven reporting (RULE.md, addendum 1, part 2). Aggregates only.

Run from the project root: .venv/bin/python docs/checks/municipal-history/quality.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

import json

import numpy as np
import pandas as pd
import yaml
from scipy.special import expit

sys.path.insert(0, "docs/checks/municipal-history")
import common as c
from build_history import CROSSWALK, locked_departments, run

from src.rlog import run_rscript

NUMBER = "coalesce(CAST(nullif(trim({c}), '') AS BIGINT), 0) AS {n}"
QUERY = """
WITH h AS (SELECT * FROM (SELECT {key}, """ + ", ".join(
    NUMBER.format(c=a, n=b) for a, b in {"PEI1": "pei1", "PEI2": "told", "PEI2_E": "listed", "PCH15": "remit"}.items()
) + """ FROM read_csv(?, {options})) WHERE muni // 100 NOT IN ({locked})),
f AS (SELECT muni, viv, hogar, count(*) FILTER (WHERE y <> 9999) AS dated, count(*) FILTER (WHERE y = 9999) AS undated
      FROM (SELECT {key}, CAST(trim(PEI5) AS BIGINT) AS y FROM read_csv(?, {options}))
      WHERE muni // 100 NOT IN ({locked}) GROUP BY ALL),
x AS (SELECT CAST(cod_2018 AS BIGINT) AS cod, CAST(cod_padre_2018 AS BIGINT) AS padre FROM read_csv(?, {options}))
SELECT coalesce(x.padre, h.muni) AS muni_2002, coalesce(x.padre, h.muni) // 100 AS departamento, count(*) AS n,
       count(*) FILTER (WHERE pei1 = 1) AS declaring, count(*) FILTER (WHERE pei1 = 1 AND dated > 0) AS visible,
       coalesce(sum(told) FILTER (WHERE pei1 = 1), 0)::BIGINT AS told,
       coalesce(sum(greatest(told - listed, 0)) FILTER (WHERE pei1 = 1), 0)::BIGINT AS unlisted,
       coalesce(sum(undated) FILTER (WHERE pei1 = 1), 0)::BIGINT AS undated,
       count(*) FILTER (WHERE remit = 1) AS remit, count(*) FILTER (WHERE remit = 1 AND pei1 = 1) AS remit_declaring
FROM h LEFT JOIN f USING (muni, viv, hogar) LEFT JOIN x ON x.cod = h.muni GROUP BY ALL ORDER BY 1
"""


def log_variance(level: float, sd: float) -> float:
    """Return the variance of log(share) when logit(share) is normal."""
    z = np.random.default_rng(0).normal(size=200_000)
    return float(np.var(np.log(expit(level + sd * z))))


def municipal_table() -> pd.DataFrame:
    """Return the counts per development municipality, checked against the study's own columns."""
    paths = yaml.safe_load(Path("config/paths.yaml").read_text(encoding="utf-8"))["microdata_2018"]
    folder, locked = Path(paths["dir"]).expanduser(), locked_departments()
    t = run(QUERY, [str(folder / "HOGAR_BDP.csv"), str(folder / "MIGRACION_BDP.csv"), CROSSWALK], locked)
    if set(t["departamento"]) & set(locked) or t["departamento"].nunique() != 18 or len(t) != 266:
        raise ValueError("not exactly the development municipalities")
    study = pd.read_csv("data/derived/dataset_dev.csv").set_index("muni_2002")
    for mine, theirs in {"n": "hogares", "declaring": "hogares_pei1", "unlisted": "emigrantes_sin_detalle"}.items():
        same = t.set_index("muni_2002")[mine].eq(study[theirs]).all()
        if not same:
            raise ValueError(f"{mine} is not the study's {theirs}")
    return t


def spreads(t: pd.DataFrame) -> pd.DataFrame:
    """Return the level and spread between municipalities of the four reporting shares, from quality.R."""
    pairs = {"listing": ("visible", "declaring"), "declaring": ("remit_declaring", "remit"),
             "emigrants_unlisted": ("unlisted", "told"), "emigrants_undated": ("undated", "told")}
    long = pd.concat([t[["muni_2002", "departamento"]].assign(what=w, k=t[k], n=t[n]) for w, (k, n) in pairs.items()])
    c.use_private_temp()
    src, dst = c.WORK / "tmp" / "q_in.csv", c.WORK / "tmp" / "q_out.csv"
    long.to_csv(src, index=False)
    run_rscript(["Rscript", str(c.HERE / "quality.R"), str(src), str(dst)])
    s = pd.read_csv(dst).set_index("what")
    s["total_share"] = [t[pairs[w][0]].sum() / t[pairs[w][1]].sum() for w in s.index]
    s["log_variance"] = [log_variance(r.level, r.sd) for r in s.itertuples()]
    s["p5"], s["p95"] = expit(s["level"] - 1.6448536 * s["sd"]), expit(s["level"] + 1.6448536 * s["sd"])
    return s


def main() -> None:
    """Write the municipal table outside the repository; totals, spreads and the three levels here."""
    t = municipal_table()
    t.to_csv(c.WORK / "quality.csv", index=False)
    s = spreads(t)
    s.round(3).to_csv(c.HERE / "quality.csv")
    y = pd.read_csv(c.HERE / "years_total.csv").set_index("anio")["emigrantes"]
    jump = float(y[2008] - (y[2007] + y[2009]) / 2)
    both = s.loc["listing", "log_variance"] + s.loc["declaring", "log_variance"]
    logs = {"listing": s.loc["listing", "log_variance"], "supported": both, "double": 4 * both}
    out = {"reporting_log_variance": {k: round(float(v), 3) for k, v in logs.items()},
           "misdated_bound": round(jump / (float(y.loc[2002:2007].sum()) + jump), 3),
           "totals": {k: int(t[k].sum()) for k in ["declaring", "visible", "told", "unlisted", "undated", "remit",
                                                   "remit_declaring"]}}
    (c.HERE / "quality.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    print(s.round(3).to_string(), json.dumps(out, indent=1), sep="\n")


if __name__ == "__main__":
    main()
