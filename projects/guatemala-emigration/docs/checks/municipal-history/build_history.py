"""Build the municipal table of 2002-2007 departures from the 2018 census (RULE.md section 1), aggregates only.

The table goes to ~/gtm-work/municipal-history/ and is never printed. The 4 test departments are dropped in the query.
Run from the project root: .venv/bin/python docs/checks/municipal-history/build_history.py [--self-test]
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

import json
import tempfile

import duckdb
import pandas as pd
import yaml

sys.path.insert(0, ".")
from src.target2018 import DEPT_CODES

HERE = Path("docs/checks/municipal-history")
WORK = Path.home() / "gtm-work" / "municipal-history"
CROSSWALK = "data/crosswalk/crosswalk_2018_to_2002.csv"
OPTIONS = "header = true, all_varchar = true, delim = ',', quote = '\"', escape = '\"', strict_mode = false"  # names hold quotes
KEY = "CAST(trim(MUNICIPIO) AS BIGINT) AS muni, CAST(trim(NUM_VIVIENDA) AS BIGINT) AS viv, " \
      "CAST(trim(NUM_HOGAR) AS BIGINT) AS hogar"
QUERY = """
WITH h AS (SELECT * FROM (SELECT {key} FROM read_csv(?, {options})) WHERE muni // 100 NOT IN ({locked})),
e AS (SELECT * FROM (SELECT {key}, CAST(trim(PEI5) AS BIGINT) AS y FROM read_csv(?, {options}))
      WHERE muni // 100 NOT IN ({locked})),
f AS (SELECT muni, viv, hogar, bool_or(y BETWEEN 2002 AND 2007) AS early, bool_or(y BETWEEN 2008 AND 2018) AS late,
             bool_or(y BETWEEN 2009 AND 2018) AS late09 FROM e GROUP BY ALL),
x AS (SELECT CAST(cod_2018 AS BIGINT) AS cod, CAST(cod_padre_2018 AS BIGINT) AS padre FROM read_csv(?, {options}))
SELECT coalesce(x.padre, h.muni) AS muni_2002, coalesce(x.padre, h.muni) // 100 AS departamento, count(*) AS n,
       count(*) FILTER (WHERE early) AS early, count(*) FILTER (WHERE late) AS late,
       count(*) FILTER (WHERE late09) AS late09, count(*) FILTER (WHERE early AND late) AS both_periods
FROM h LEFT JOIN f USING (muni, viv, hogar) LEFT JOIN x ON x.cod = h.muni GROUP BY ALL ORDER BY 1
"""
YEARS = """
SELECT y AS anio, count(*) AS emigrantes FROM (SELECT {key}, CAST(trim(PEI5) AS BIGINT) AS y FROM read_csv(?, {options}))
WHERE muni // 100 NOT IN ({locked}) GROUP BY ALL ORDER BY 1
"""


def locked_departments() -> list[int]:
    """Return the codes of the 4 test departments."""
    names = json.loads(Path("config/test_departments.json").read_text(encoding="utf-8"))["test_departments"]
    codes = sorted(DEPT_CODES[n] for n in names)
    if len(codes) != 4:
        raise ValueError("expected 4 test departments")
    return codes


def run(query: str, files: list[str], locked: list[int]) -> pd.DataFrame:
    """Run one aggregate query; an engine error is reported by type only, since its text may quote a record."""
    sql = query.format(key=KEY, options=OPTIONS, locked=", ".join(map(str, locked)))
    failed = ""
    try:
        with duckdb.connect() as con:
            con.execute("SET threads = 3")
            return con.execute(sql, files).df()
    except duckdb.Error as e:
        failed = type(e).__name__
    raise RuntimeError(f"the query failed: {failed}")


def self_test() -> None:
    """Invented households: both periods, no year, a split municipality and a test department."""
    head_h, head_e = "MUNICIPIO,NUM_VIVIENDA,NUM_HOGAR", "MUNICIPIO,NUM_VIVIENDA,NUM_HOGAR,PEI5"
    homes = ["101,1,1", "101,1,2", "101,2,1", "101,3,1", "102,1,1", "1201,1,1"]
    people = ["101,1,1,2007", "101,1,1,2008", "101,1,2,2002", "101,2,1,9999", "102,1,1,2018", "102,1,1,2010",
              "1201,1,1,2005"]
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        (t / "h.csv").write_text("\n".join([head_h, *homes]) + "\n", encoding="utf-8-sig")
        (t / "e.csv").write_text("\n".join([head_e, *people]) + "\n", encoding="utf-8-sig")
        (t / "x.csv").write_text("cod_2018,cod_padre_2018\n102,101\n", encoding="utf-8")
        got = run(QUERY, [str(t / "h.csv"), str(t / "e.csv"), str(t / "x.csv")], [12])
        years = run(YEARS, [str(t / "e.csv")], [12])
        if got.to_numpy().tolist() != [[101, 1, 5, 2, 2, 1, 1]] or 2005 in set(years["anio"]):
            raise AssertionError("the query is wrong on the invented households")
        both = run(QUERY, [str(t / "h.csv"), str(t / "e.csv"), str(t / "x.csv")], [99])
        if 12 not in set(both["departamento"]):
            raise AssertionError("the filter test cannot fail: the invented test department never appears")
    print("self-test passed")


def main() -> None:
    """Write the municipal table outside the repository and the development totals here."""
    self_test()
    if "--self-test" in sys.argv:
        return
    paths = yaml.safe_load(Path("config/paths.yaml").read_text(encoding="utf-8"))["microdata_2018"]
    folder = Path(paths["dir"]).expanduser()
    homes, people = str(folder / "HOGAR_BDP.csv"), str(folder / "MIGRACION_BDP.csv")
    locked = locked_departments()
    table = run(QUERY, [homes, people, CROSSWALK], locked)
    if set(table["departamento"]) & set(locked) or table["departamento"].nunique() != 18 or len(table) != 266:
        raise ValueError("the table does not hold exactly the 266 development municipalities")
    study = pd.read_csv("data/derived/dataset_dev.csv").set_index("muni_2002")
    t = table.set_index("muni_2002")
    for mine, theirs in {"n": "hogares", "late": "hogares_emig_2008_2018", "late09": "hogares_emig_2009_2018"}.items():
        if not t[mine].eq(study[theirs].reindex(t.index)).all():
            raise ValueError(f"{mine} is not the study's {theirs}")
    WORK.mkdir(parents=True, exist_ok=True)
    table.to_csv(WORK / "municipal_history.csv", index=False)
    years = run(YEARS, [people], locked)
    if years["emigrantes"].min() < 10:
        raise ValueError("a yearly total is under 10")
    years.to_csv(HERE / "years_total.csv", index=False)
    total = {c: int(table[c].sum()) for c in ["n", "early", "late", "late09", "both_periods"]}
    total["municipalities"] = len(table)
    total["municipalities_with_under_10_history_households"] = int((table["early"] < 10).sum())
    (HERE / "totals.json").write_text(json.dumps(total, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(total))


if __name__ == "__main__":
    main()
