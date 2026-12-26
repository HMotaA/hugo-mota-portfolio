"""B-051: full-covariance check of the municipality types (BIC by k, ARI at k = 2, held/changed reading)."""

import json
import sys
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from sklearn.metrics import adjusted_rand_score
from sklearn.mixture import GaussianMixture

from src import gmm_types as gt
from src import predict_base as pb
from src import types_muni as tm
from src.dataset import DEPT_CODES
from src.step9 import test_frames
from src.themes import load_config

HIGH_TYPE = 2
N_ARGS = 6


def fit_full(x: np.ndarray, k: int, seed: int, n_init: int) -> GaussianMixture:
    """Full-covariance mixture with k components, k-means starts, fixed seed (otherwise as gmm_types.fit_gmm)."""
    return GaussianMixture(n_components=k, covariance_type="full", reg_covar=1e-6, max_iter=1000, tol=1e-6,
                          n_init=n_init, init_params="kmeans", random_state=seed).fit(x)


def bic_table(x: np.ndarray) -> pd.DataFrame:
    """Columns k, bic_diag, bic_full for k in gt.KS, each k with gt.N_INIT starts and seed gt.child_seed(0, k-1, 9)."""
    rows = []
    for k in gt.KS:
        seed = gt.child_seed(0, k - 1, len(gt.KS))
        bic_diag = float(gt.fit_gmm(x, k, seed, gt.N_INIT).bic(x))
        bic_full = float(fit_full(x, k, seed, gt.N_INIT).bic(x))
        rows.append({"k": k, "bic_diag": bic_diag, "bic_full": bic_full})
    return pd.DataFrame(rows, columns=["k", "bic_diag", "bic_full"])


def match(diag: np.ndarray, full: np.ndarray) -> dict[int, int]:
    """For each full label, the diagonal label it overlaps most (ties to the smaller diagonal label)."""
    out: dict[int, int] = {}
    for f in sorted(set(int(v) for v in full)):
        counts = np.bincount(diag[full == f], minlength=int(diag.max()) + 1)
        out[int(f)] = int(np.argmax(counts))
    return out


def verdict(diag_types: np.ndarray, full_labels: np.ndarray, frame: pd.DataFrame) -> dict[str, Any]:
    """ARI, shares per full type (types_muni.shares), the type matching diagonal type 2 and the held/changed reading."""
    ari = float(adjusted_rand_score(diag_types, full_labels))
    m = match(diag_types, full_labels)
    sh = tm.shares(frame.assign(muestra="desarrollo", tipo=full_labels))
    rates = {int(row["tipo"]): float(row["cuota_2018"]) for _, row in sh.iterrows()}
    higher = max(rates, key=lambda t: rates[t])
    held = ari >= gt.ARI_MIN and m[higher] == HIGH_TYPE
    return {"ari_k2": ari, "emparejamiento": {str(f): d for f, d in m.items()},
            "cuotas": sh.drop(columns=["muestra"]).to_dict("records"),
            "tipo_mayor_cuota": int(higher), "lectura": "se mantiene" if held else "cambia"}


def main(argv: list[str]) -> int:
    """CLI: dataset_all geo themes test_json assignment_csv out_dir; writes full_cov.csv and full_cov_resumen.json."""
    if len(argv) != N_ARGS:
        raise ValueError("usage: dataset_all geo themes test_json assignment_csv out_dir")
    data_csv, geo_csv, themes_json, test_json, assign_csv, out_dir = argv
    names = json.loads(Path(test_json).read_text(encoding="utf-8"))["test_departments"]
    codes = {DEPT_CODES[n] for n in names}
    tr, te = test_frames(pd.read_csv(data_csv), pd.read_csv(geo_csv), load_config(Path(themes_json)), codes)
    xtr, _ = pb.standardise(tr, te, tm.INPUTS)
    table = bic_table(xtr)
    full = fit_full(xtr, 2, gt.child_seed(0, 1, len(gt.KS)), gt.N_INIT).predict(xtr)
    a = pd.read_csv(assign_csv)
    dev = a[a["muestra"] == "desarrollo"].set_index("muni_2002")["tipo"]
    diag_types = dev.reindex(tr["muni_2002"]).to_numpy()
    out = verdict(diag_types, full + 1, tr[["muni_2002", "departamento", pb.EARLIER, "y", "n"]].reset_index(drop=True))
    out["k_mejor_full"] = int(table.loc[table["bic_full"].idxmin(), "k"])
    out_path = Path(out_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    table.to_csv(out_path / "full_cov.csv", index=False)
    pd.DataFrame(out["cuotas"]).to_csv(out_path / "full_cov_cuotas.csv", index=False)
    (out_path / "full_cov_resumen.json").write_text(json.dumps(out, indent=1, sort_keys=True, allow_nan=False) + "\n",
                                                    encoding="utf-8")
    print(json.dumps({"ari_k2": round(out["ari_k2"], 4), "k_mejor_full": out["k_mejor_full"],  # noqa: T201 - one result line
                      "lectura": out["lectura"]}))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
