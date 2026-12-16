# Brief B-049: resumable, parallel stability refits of the spatial sensitivity (spec brief)

## Goal
Create `src/spatial_refits.py` with the constant and 3 functions plus `main` below. The tests in
`tests/test_spatial_refits.py` must pass. Do not edit any test.

## Files to read (only these; everything else you need is in this brief)
- `tests/test_spatial_refits.py`
- **Do not read `docs/`, `data/`, `config/`, `briefs/`, `sealed/`, `reports/`** or any other file in `src/`.
- **Never open, print or run anything on the raw census files or the sealed and reports folders**; the judge runs
  the module.

## Context
The spatial sensitivity fits one model per theme with a spatial term in R. Each refit drops 3 whole departments and
fits one model on one neighbour graph: 2 graphs x 10 models x 200 subsets = 4,000 fits of about 2 minutes each, run
in a thread pool over a night. Each refit writes its own result file, so a stopped run resumes where it stopped. A
refit that fails in R is recorded as a `.fail` file holding R's error and is never retried.

Functions you call from other modules (do not open them):
- `src.spatial.run_r(r_script: Path, mode: str, frame: pd.DataFrame, neighbours: Path, terms: list[str],
  name: str = "") -> pd.DataFrame`: runs R; returns one row per term (columns `modelo, termino, estimado, ee,
  edf_espacial`); raises `subprocess.CalledProcessError` (with `.stderr`) when R fails. Call it as `sp.run_r(...)`
  after `from src import spatial as sp` (the tests replace `sp.run_r`).
- `src.part2`: imported as `from src import part2 as p2`. Uses: `p2.model_frame(data: pd.DataFrame, geo:
  pd.DataFrame, config: dict) -> pd.DataFrame` (has a `departamento` column), `p2.model_specs() -> list[tuple[str,
  list[str]]]`, `p2.subsets(depts: list[int], n_sub: int, drop: int, seed: int) -> list[tuple[int, ...]]`, and the
  constants `p2.N_SUB`, `p2.DROP`, `p2.SEED`.
- `src.themes.load_config(path) -> dict`.

## Constants (copy exactly)
```python
N_MODELS = 10
```

## Functions (exact signatures and rules)
```python
def job_path(work: Path, grafo: str, modelo: str, k: int) -> Path:
    """Return the result file of one refit, work/grafo/modelo/kkk.csv (a failure uses the suffix .fail)."""
    # work / grafo / modelo / f"{k:03d}.csv"

def run_job(frame: pd.DataFrame, drop: tuple[int, ...], grafo: str, nb_csv: Path, modelo: str, terms: list[str],
            k: int, r_script: Path, work: Path) -> Path:
    """Fit one refit without the drop departments unless its .csv or .fail exists; write a part file, then rename."""
    # out = job_path(work, grafo, modelo, k); fail = out.with_suffix(".fail")
    # If out exists: return out.  Else if fail exists: return fail.   (no R call in either case)
    # Make out.parent (parents=True, exist_ok=True).
    # t = sp.run_r(r_script, "sens", frame[~frame["departamento"].isin(drop)], nb_csv, terms, modelo)
    # On subprocess.CalledProcessError as e: write str(e.stderr or e) to fail.with_name(f"{k:03d}.part.fail")
    #   (utf-8), os.replace it onto fail, return fail.
    # Otherwise: t.assign(k=k).to_csv(out.with_name(f"{k:03d}.part.csv"), index=False), os.replace that file onto
    #   out, return out.

def run_all(frame: pd.DataFrame, drops: list[tuple[int, ...]], graphs: dict[str, Path],
            specs: list[tuple[str, list[str]]], r_script: Path, work: Path, workers: int) -> list[Path]:
    """Every (graph, model, subset) refit, in that order; workers > 1 runs them in a thread pool of that size."""
    # Raise ValueError if workers < 1.
    # jobs = [(g, nb, m, terms, k, drop) for g, nb in graphs.items() for m, terms in specs
    #         for k, drop in enumerate(drops)]
    # Each job calls run_job(frame, drop, g, nb, m, terms, k, r_script, work).
    # workers == 1: a plain loop. Otherwise ThreadPoolExecutor(max_workers=workers) and pool.map over jobs, so the
    # returned list keeps the jobs' order whatever the workers.

def main(argv: list[str]) -> int:
    """CLI: dataset_csv geo_csv themes_json r_script work_dir workers grafo=neighbours_csv [more grafo=...]."""
    # Raise ValueError if len(argv) < 7.
    # data_csv, geo_csv, themes_json, r_script, work_dir, workers = argv[:6]
    # Each later argument is "name=path" (split at the first "="): raise ValueError if the name or the path is
    #   empty or the name repeats; graphs[name] = Path(path), in argument order.
    # frame = p2.model_frame(pd.read_csv(data_csv), pd.read_csv(geo_csv), load_config(themes_json))
    # drops = p2.subsets(sorted(frame["departamento"].unique().tolist()), p2.N_SUB, p2.DROP, p2.SEED)
    # os.environ.update(dict.fromkeys(["OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS"], "1"))
    # paths = run_all(frame, drops, graphs, p2.model_specs()[:N_MODELS], Path(r_script), Path(work_dir),
    #                 int(workers))
    # print(json.dumps({"ajustes": len(paths), "fallidos": sum(p.suffix == ".fail" for p in paths)}))
    # Return 0.
```
End the file with `if __name__ == "__main__": sys.exit(main(sys.argv[1:]))`.

## Known pitfalls
- Call R only through `sp.run_r` (the module attribute), never `from src.spatial import run_r`: the tests replace it.
- A result that exists must not be refitted, and a `.fail` that exists must not be retried.
- The returned list must be in job order for any number of workers (`pool.map`, not `as_completed`).
- Write to the part file first and rename it with `os.replace`, so a stopped run never leaves a half-written result.
- Imports: `json`, `os`, `subprocess`, `sys`, `concurrent.futures.ThreadPoolExecutor`, `pathlib.Path`, `pandas`.

## How to work
- Create the file with the write tool, then run the checks. Fix a failing check with small targeted edits.
- Run commands from the current folder; don't `cd`. Keep your reasoning short.

## Rules
- Only create `src/spatial_refits.py`. No other file. Type hints and a one-line docstring on every function (the
  docstrings above, word for word). Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `/opt/anaconda3/bin/python3 -m ruff check src tests && /opt/anaconda3/bin/python3 -m pytest -q tests/test_spatial_refits.py tests/test_src_hygiene.py`
