"""Prereg-part4 §6 hand check: 3 cells of crossing 2 from the raw CSVs by a separate query; aggregates only.

Run from the project root: .venv/bin/python docs/checks/part4_hand_check.py <project folder>
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[0]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

import json, sys
import duckdb
import pandas as pd

RAW = Path.home() / "Documents/Datos Guatemala/db_csv_"
OPTS = "all_varchar=true, header=true, quote='\"', escape='\"', delim=','"
proj = Path(sys.argv[1])
sys.path.insert(0, str(proj))
from src.dataset import DEPT_CODES  # noqa: E402
test = sorted(DEPT_CODES[n] for n in json.loads((proj / "config/test_departments.json").read_text())["test_departments"])
CELLS = [("hombres 15-19 rural", 1, 15, 19, 2), ("mujeres 20-29 urbana", 2, 20, 29, 1), ("hombres 30-44 rural", 1, 30, 44, 2)]
con = duckdb.connect()
con.execute(f"""CREATE TABLE hog AS SELECT trim(MUNICIPIO)::INT mun, trim(NUM_VIVIENDA)::BIGINT viv,
  trim(NUM_HOGAR)::INT hog, trim(AREA)::INT area FROM read_csv('{RAW / "HOGAR_BDP.csv"}', {OPTS})""")
con.execute(f"""CREATE TABLE per AS SELECT trim(MUNICIPIO)::INT mun, trim(NUM_VIVIENDA)::BIGINT viv,
  trim(NUM_HOGAR)::INT hog, trim(PCP6)::INT sex, trim(PCP7)::INT age
  FROM read_csv('{RAW / "PERSONA - BDP.csv"}', {OPTS}) WHERE trim(PCP5) <> '15'""")
con.execute(f"""CREATE TABLE mig AS SELECT trim(MUNICIPIO)::INT mun, trim(NUM_VIVIENDA)::BIGINT viv,
  trim(NUM_HOGAR)::INT hog, trim(PEI3)::INT sex, trim(PEI4)::INT age, trim(PEI5)::INT yr
  FROM read_csv('{RAW / "MIGRACION_BDP.csv"}', {OPTS})""")
tl = ",".join(map(str, test))
rows = []
for label, sex, lo, hi, area in CELLS:
    stay = con.execute(f"""SELECT count(*) FROM per JOIN hog USING (mun, viv, hog), range(2008, 2018) r(t)
      WHERE per.sex = {sex} AND hog.area = {area} AND mun // 100 NOT IN ({tl})
      AND age - (2018 - t) BETWEEN {lo} AND {hi}""").fetchone()[0]
    em = con.execute(f"""SELECT count(*), count(*) FILTER (WHERE t = yr) FROM mig JOIN hog USING (mun, viv, hog),
      range(2008, 2018) r(t) WHERE mig.sex = {sex} AND hog.area = {area} AND mun // 100 NOT IN ({tl})
      AND yr BETWEEN 2008 AND 2018 AND t <= yr AND age - (yr - t) BETWEEN {lo} AND {hi}""").fetchone()
    c = pd.read_parquet(proj / "sealed/person_years/cells_a.parquet",
                        filters=[("sex", "==", sex), ("area", "==", area), ("t", "<=", 2017)])
    c = c[~c["dep"].isin(test) & c["age_b"].between(lo, hi)]
    rows.append({"celda": label, "py_sql": stay + em[0], "ev_sql": em[1], "py_celdas": int(c["py"].sum()),
                 "ev_celdas": int(c["ev"].sum())})
out = pd.DataFrame(rows)
out["coincide"] = (out["py_sql"] == out["py_celdas"]) & (out["ev_sql"] == out["ev_celdas"])
print(out.to_string(index=False))
if out.empty or not out["coincide"].all():
    raise SystemExit("the hand check found a difference")
