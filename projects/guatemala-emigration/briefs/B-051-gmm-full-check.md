# Brief B-051: full-covariance check of the municipality types (spec brief)

## Goal
Create `src/gmm_full_check.py` with the 4 functions plus `main` below. The tests in `tests/test_gmm_full_check.py`
must pass. Do not edit any test.

## Files to read (only these; everything else you need is in this brief)
- `tests/test_gmm_full_check.py`
- **Do not read `docs/`, `data/`, `config/`, `briefs/`, `sealed/`, `reports/`** or any other file in `src/`.
- **Never open, print or run anything on the raw census files or the sealed and reports folders**; the judge runs
  the module.

## Context
The municipality types were found with a diagonal-covariance Gaussian mixture. This check refits the same data with
a full covariance, compares BIC by k for both forms, and at k = 2 compares the two assignments (adjusted Rand index)
and the emigration share of each full-covariance type. The reading is "se mantiene" (held) when the ARI is at least
0.8 and the full type with the higher share matches diagonal type 2; otherwise "cambia" (changed).

Names you use from other modules (do not open them; import exactly as written):
- `from src import gmm_types as gt`: `gt.KS` (list of k), `gt.N_INIT`, `gt.ARI_MIN` (0.8),
  `gt.child_seed(stream: int, index: int, count: int) -> int`, `gt.fit_gmm(x, k, seed, n_init) -> GaussianMixture`
  (the diagonal form).
- `from src import predict_base as pb`: `pb.EARLIER` (a column name), `pb.standardise(tr, te, cols) -> (xtr, xte)`.
- `from src import types_muni as tm`: `tm.INPUTS` (12 column names), `tm.shares(df) -> pd.DataFrame` with columns
  `tipo, muestra, municipios, emig_previa_media, cuota_2018, ic_inf, ic_sup` (one row per type and sample).
- `from src.dataset import DEPT_CODES`, `from src.step9 import test_frames`, `from src.themes import load_config`.
  Call `test_frames` and `load_config` by these module-level names (the tests replace them).
- `from sklearn.metrics import adjusted_rand_score`, `from sklearn.mixture import GaussianMixture` (call
  `adjusted_rand_score` by this module-level name; a test replaces it).

## Functions (exact signatures and rules)
```python
def fit_full(x: np.ndarray, k: int, seed: int, n_init: int) -> GaussianMixture:
    """Full-covariance mixture with k components, k-means starts, fixed seed (otherwise as gmm_types.fit_gmm)."""
    # GaussianMixture(n_components=k, covariance_type="full", reg_covar=1e-6, max_iter=1000, tol=1e-6,
    #                 n_init=n_init, init_params="kmeans", random_state=seed).fit(x)

def bic_table(x: np.ndarray) -> pd.DataFrame:
    """Columns k, bic_diag, bic_full for k in gt.KS, each k with gt.N_INIT starts and seed gt.child_seed(0, k-1, 9)."""
    # For each k in gt.KS: seed = gt.child_seed(0, k - 1, len(gt.KS));
    #   bic_diag = float(gt.fit_gmm(x, k, seed, gt.N_INIT).bic(x)); bic_full = float(fit_full(x, k, seed, gt.N_INIT).bic(x))
    # One row per k, columns in this order: k, bic_diag, bic_full.

def match(diag: np.ndarray, full: np.ndarray) -> dict[int, int]:
    """For each full label, the diagonal label it overlaps most (ties to the smaller diagonal label)."""
    # For each full label f in sorted order: counts = np.bincount(diag[full == f], minlength=int(diag.max()) + 1);
    # out[int(f)] = int(np.argmax(counts))   (argmax returns the first, i.e. smaller, label on a tie)

def verdict(diag_types: np.ndarray, full_labels: np.ndarray, frame: pd.DataFrame) -> dict:
    """ARI, shares per full type (types_muni.shares), the type matching diagonal type 2 and the held/changed reading."""
    # ari = float(adjusted_rand_score(diag_types, full_labels)); m = match(diag_types, full_labels)
    # sh = tm.shares(frame.assign(muestra="desarrollo", tipo=full_labels))
    # rates = {int(tipo): cuota_2018} from sh; higher = the full type with the largest cuota_2018
    # held = ari >= gt.ARI_MIN and m[higher] == 2
    # Return {"ari_k2": ari, "emparejamiento": {str(f): d for f, d in m.items()},
    #         "cuotas": sh without the column "muestra", as a list of records (to_dict("records")),
    #         "tipo_mayor_cuota": int(higher), "lectura": "se mantiene" if held else "cambia"}

def main(argv: list[str]) -> int:
    """CLI: dataset_all geo themes test_json assignment_csv out_dir; writes full_cov.csv and full_cov_resumen.json."""
    # Raise ValueError unless len(argv) == 6. data_csv, geo_csv, themes_json, test_json, assign_csv, out_dir = argv
    # names = json.loads(Path(test_json).read_text(encoding="utf-8"))["test_departments"]; codes = {DEPT_CODES[n] ...}
    # tr, te = test_frames(pd.read_csv(data_csv), pd.read_csv(geo_csv), load_config(Path(themes_json)), codes)
    # xtr, _ = pb.standardise(tr, te, tm.INPUTS); table = bic_table(xtr)
    # full = fit_full(xtr, 2, gt.child_seed(0, 1, len(gt.KS)), gt.N_INIT).predict(xtr)
    # a = pd.read_csv(assign_csv); keep rows with muestra == "desarrollo"; index by muni_2002; column tipo;
    # diag_types = that column looked up at tr["muni_2002"] (in tr's order), as a numpy array
    # out = verdict(diag_types, full + 1, tr[["muni_2002", "departamento", pb.EARLIER, "y", "n"]].reset_index(drop=True))
    # out["k_mejor_full"] = int(k of the row with the smallest bic_full)
    # Make out_dir (parents=True, exist_ok=True); table.to_csv(out_dir/"full_cov.csv", index=False);
    # write json.dumps(out, indent=1, sort_keys=True) + "\n" to out_dir/"full_cov_resumen.json";
    # print(json.dumps({"ari_k2": round(out["ari_k2"], 4), "k_mejor_full": out["k_mejor_full"],
    #                   "lectura": out["lectura"]})); return 0
```
End the file with `if __name__ == "__main__": sys.exit(main(sys.argv[1:]))`.

## Known pitfalls
- Read `gt.KS` and `gt.N_INIT` when the function runs (as `gt.KS`), never copy them into module constants: the tests
  change them.
- The diagonal types are looked up by municipality, in the order of `tr`, not in the file's order.
- `full + 1` turns the mixture's labels 0/1 into types 1/2 before the comparison.
- Imports: `json`, `sys`, `pathlib.Path`, `numpy`, `pandas`, and the names listed above.

## How to work
- Create the file with the write tool, then run the checks. Fix a failing check with small targeted edits.
- Run commands from the current folder; don't `cd`. Keep your reasoning short.

## Rules
- Only create `src/gmm_full_check.py`. No other file. Type hints and a one-line docstring on every function (the
  docstrings above, word for word). Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `/opt/anaconda3/bin/python3 -m ruff check src tests && /opt/anaconda3/bin/python3 -m pytest -q tests/test_gmm_full_check.py tests/test_src_hygiene.py`
