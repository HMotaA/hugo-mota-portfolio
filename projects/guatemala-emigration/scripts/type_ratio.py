"""Ratio of the two municipality types' 2018 shares, with whole departments resampled (computed after, F11).

Descriptive: the types and their shares were known before this was written. The published intervals per type resample
municipalities; this one resamples the 18 development departments, the independent units.
"""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

SEED = 20261208
STREAM = 20
DRAWS = 20_000


def ratio(events: np.ndarray, base: np.ndarray, rows: np.ndarray) -> np.ndarray:
    """Return type 2's share over type 1's for each row of department positions (columns: type 1, type 2)."""
    share = events[rows].sum(axis=-2) / base[rows].sum(axis=-2)
    return share[..., 1] / share[..., 0]


def summary(root: Path) -> dict[str, object]:
    """Return the ratio, its department-bootstrap interval and in how many departments type 2 is higher."""
    types = pd.read_csv(root / "reports/tipos_municipios/asignacion.csv")
    target = pd.read_csv(root / "data/derived/target_2018_dev.csv")
    dev = types[types["muestra"] == "desarrollo"].merge(
        target[["muni_2002", "hogares", "hogares_emig_2008_2018"]], on="muni_2002", validate="one_to_one"
    )
    wide = dev.pivot_table(
        index="departamento", columns="tipo", values=["hogares_emig_2008_2018", "hogares"], aggfunc="sum", fill_value=0
    )
    events, base = wide["hogares_emig_2008_2018"].to_numpy(float), wide["hogares"].to_numpy(float)
    n = len(wide)
    rng = np.random.default_rng(np.random.SeedSequence(SEED, spawn_key=(STREAM,)))
    draws = ratio(events, base, rng.integers(0, n, (DRAWS, n)))
    both = (base > 0).all(axis=1)
    share = events[both] / base[both]
    return {
        "etiqueta": "computed after",
        "razon": round(float(ratio(events, base, np.arange(n))), 2),
        "ic": [round(float(q), 2) for q in np.quantile(draws, [0.025, 0.975])],
        "departamentos": n,
        "departamentos_con_ambos": int(both.sum()),
        "tipo_2_mayor": int((share[:, 1] > share[:, 0]).sum()),
        "remuestras": DRAWS,
        "semilla": f"SeedSequence({SEED}, spawn_key=({STREAM},))",
    }


if __name__ == "__main__":
    ROOT = Path(__file__).resolve().parents[1]
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "reports/tipos_municipios/razon.json"
    result = summary(ROOT)
    out.write_text(json.dumps(result, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    row = pd.DataFrame([{"razon": result["razon"], "ic_inf": result["ic"][0], "ic_sup": result["ic"][1]}])
    row.to_csv(out.with_suffix(".csv"), index=False)  # the same three numbers, for interval_check.py
