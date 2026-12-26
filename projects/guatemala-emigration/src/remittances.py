"""Municipal share of households receiving remittances (PCH15), with Wilson 95% intervals."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from src.dataset import DEPT_CODES
from src.target2018 import parent_codes

MIN_CELL = 10
MIN_BASE = 1000
NO = 2
N_ARGS = 4
Z95 = 1.959963984540054
COLUMNS = ["muni_2002", "departamento", "conjunto", "hogares_base", "si", "no_declarado", "cuota", "ic_inf", "ic_sup",
           "mostrado"]


def load(path: Path) -> pd.DataFrame:
    """Read MUNICIPIO (int64) and PCH15 (1, 2, or 0 for any other value or a blank) from the household file."""
    raw = pd.read_csv(path, usecols=["MUNICIPIO", "PCH15"], dtype=str, encoding="utf-8-sig")
    muni = raw["MUNICIPIO"].str.strip().astype("int64")
    code = raw["PCH15"].fillna("").str.strip()
    pch15 = np.where(code == "1", 1, np.where(code == "2", 2, 0)).astype("int64")
    return pd.DataFrame({"muni": muni, "pch15": pch15})


def by_municipality(h: pd.DataFrame, parents: dict[int, int]) -> pd.DataFrame:
    """Count per 2002 municipality si (1), no (2) and no_declarado (other); departamento = muni_2002 // 100."""
    df = pd.DataFrame({"muni_2002": h["muni"].map(lambda x: parents.get(x, x)).astype("int64"),
                       "pch15": h["pch15"].to_numpy()})
    df["si"] = (df["pch15"] == 1).astype("int64")
    df["no"] = (df["pch15"] == NO).astype("int64")
    df["no_declarado"] = (df["pch15"] == 0).astype("int64")
    c = df.groupby("muni_2002", sort=True)[["si", "no", "no_declarado"]].sum().reset_index()
    c["departamento"] = (c["muni_2002"] // 100).astype("int64")
    return c[["muni_2002", "departamento", "si", "no", "no_declarado"]]


def wilson(k: np.ndarray, n: np.ndarray, z: float) -> tuple[np.ndarray, np.ndarray]:
    """Wilson score interval for k successes out of n (n > 0), as two arrays (low, high)."""
    k = np.asarray(k, dtype=float)
    n = np.asarray(n, dtype=float)
    p = k / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return centre - half, centre + half


def publish(c: pd.DataFrame, test_depts: set[int]) -> pd.DataFrame:
    """Build the COLUMNS table: base si + no; share and interval only if si, no >= MIN_CELL and base >= MIN_BASE."""
    si = c["si"].to_numpy(dtype="int64")
    no = c["no"].to_numpy(dtype="int64")
    base = si + no
    shown = (si >= MIN_CELL) & (no >= MIN_CELL) & (base >= MIN_BASE)
    conjunto = np.where(np.isin(c["departamento"].to_numpy(), sorted(test_depts)), "prueba", "desarrollo")
    for s in ("desarrollo", "prueba"):
        in_set = conjunto == s
        if (in_set & ~shown & (base > 0)).sum() == 1 and (in_set & shown).any():
            idx = np.flatnonzero(in_set & shown)
            shown[idx[np.argmin(si[idx])]] = False
    safe = np.where(base > 0, base, 1)
    lo, hi = wilson(si, safe, Z95)
    share = si / safe
    si_col = pd.Series(si, dtype="Int64").mask(~shown)
    t = pd.DataFrame({"muni_2002": c["muni_2002"].to_numpy(),
                      "departamento": c["departamento"].to_numpy(),
                      "conjunto": conjunto,
                      "hogares_base": base,
                      "si": si_col,
                      "no_declarado": c["no_declarado"].to_numpy(),
                      "cuota": np.where(shown, share, np.nan),
                      "ic_inf": np.where(shown, lo, np.nan),
                      "ic_sup": np.where(shown, hi, np.nan),
                      "mostrado": shown})
    return t[COLUMNS]


def main(argv: list[str]) -> int:
    """CLI: hogar_csv crosswalk_csv test_json out_dir; writes remesas_municipio.csv and resumen.json; prints totals."""
    if len(argv) != N_ARGS:
        raise ValueError("usage: remittances hogar_csv crosswalk_csv test_json out_dir")
    hogar_csv, crosswalk_csv, test_json, out_dir = argv
    names = json.loads(Path(test_json).read_text(encoding="utf-8"))["test_departments"]
    test_codes = {DEPT_CODES[n] for n in names}
    c = by_municipality(load(Path(hogar_csv)), parent_codes(Path(crosswalk_csv)))
    t = publish(c, test_codes)
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    t.to_csv(out / "remesas_municipio.csv", index=False)
    summary = {"hogares_si": int(c["si"].sum()), "hogares_no": int(c["no"].sum()),
               "hogares_no_declarado": int(c["no_declarado"].sum()), "municipios": len(t),
               "municipios_mostrados": int(t["mostrado"].sum())}
    (out / "resumen.json").write_text(json.dumps(summary, indent=1, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps(summary))  # noqa: T201 - one result line
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
