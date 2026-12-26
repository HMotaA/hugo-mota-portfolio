# Brief B-135: refuse a stale partial run (exact-code brief, one new file and seven small edits)

## Goal
Create `src/run_inputs.py` and make the small edits below. The tests in `tests/test_run_inputs.py` must pass. Do not
edit any test.

## Files to read (only these; everything else you need is in this brief)
- `tests/test_run_inputs.py`
- the seven files under `src/` named in the edits
- **Do not read `docs/`, `data/`, `briefs/`, `sealed/`, `reports/`, `results/`, `extraction/`, `contracts/`** or any
  other file in `src/`.
- **Never run a module's `main` on real data and never run anything in the scripts folder**; the judge does.

## Context
Long runs save each finished part and skip it when they start again. If an input changed in between, old and new parts
were mixed with no message. `guard` records a hash of each input beside the parts and refuses a run whose inputs differ.
`per_department` must also stop when a count is missing instead of skipping it.

## The new file and the edits (copy exactly)
```diff
diff --git a/src/run_inputs.py b/src/run_inputs.py
new file mode 100644
--- /dev/null
+++ b/src/run_inputs.py
@@ -0,0 +1,38 @@
+"""Refuse to resume a run whose inputs changed since its saved parts were made (final review, F24)."""
+
+import hashlib
+import json
+from pathlib import Path
+
+import pandas as pd
+
+
+def digest(value: object) -> str:
+    """Return the SHA-256 of a table (names, types, values, order), of a file's bytes, or of another value's repr."""
+    if isinstance(value, pd.DataFrame):
+        head = repr([(str(c), str(t)) for c, t in value.dtypes.items()]).encode()
+        rows = pd.util.hash_pandas_object(value, index=False).to_numpy().tobytes()
+        return hashlib.sha256(head + rows).hexdigest()
+    if isinstance(value, Path):
+        return hashlib.sha256(value.read_bytes()).hexdigest()
+    return hashlib.sha256(repr(value).encode()).hexdigest()
+
+
+def guard(folder: Path, parts: str, record: str = "inputs.json", **inputs: object) -> None:
+    """Record the inputs' hashes in folder/record; raise ValueError if saved parts were made from other inputs.
+
+    parts is the glob of the finished files a run would reuse; unfinished ones (".part.") do not count. Saved parts
+    with no record are refused too: nothing says what they were made from.
+    """
+    stamp = folder / record
+    now = {name: digest(value) for name, value in inputs.items()}
+    saved = [p for p in folder.glob(parts) if ".part." not in p.name]
+    if saved and not stamp.exists():
+        raise ValueError(f"{folder}: {len(saved)} saved parts with no {record}; use an empty folder")
+    if saved:
+        before = json.loads(stamp.read_text(encoding="utf-8"))
+        changed = sorted(k for k in before.keys() | now.keys() if before.get(k) != now.get(k))
+        if changed:
+            raise ValueError(f"{folder}: saved parts were made from other inputs ({', '.join(changed)})")
+    folder.mkdir(parents=True, exist_ok=True)
+    stamp.write_text(json.dumps(now, indent=1, sort_keys=True) + "\n", encoding="utf-8")
diff --git a/src/part4_bakeoff.py b/src/part4_bakeoff.py
--- a/src/part4_bakeoff.py
+++ b/src/part4_bakeoff.py
@@ -11,15 +11,17 @@
 from src import part4_folds as pf
 from src import part4_score as sc
 from src.dataset import DEPT_CODES
+from src.run_inputs import guard
 from src.themes import load_config
 
 
 def fold_predictions(frame: pd.DataFrame, keys: list[str], workdir: Path) -> pd.DataFrame:
     """Held-out predictions of every model for every department (folds by sorted code), one parquet per fold.
 
-    A fold whose file exists is read, not refitted. Columns: the frame's columns, fold, then one column per model in
-    sc.ORDER, then mlp_0..mlp_4 (the ensemble members).
+    A fold whose file exists is read, not refitted; saved folds made from other inputs are refused. Columns: the
+    frame's columns, fold, then one column per model in sc.ORDER, then mlp_0..mlp_4 (the ensemble members).
     """
+    guard(workdir, "fold_*.parquet", frame=frame, keys=keys, models=sc.ORDER)
     parts = []
     for f, d in enumerate(sorted(frame["dep"].unique())):
         path = workdir / f"fold_{f:02d}.parquet"
diff --git a/src/part4_final.py b/src/part4_final.py
--- a/src/part4_final.py
+++ b/src/part4_final.py
@@ -12,6 +12,7 @@
 
 from src import part4_folds as pf
 from src import part4_ml as ml
+from src.run_inputs import guard
 
 N_REFITS = 200
 FOLDS_DIR = Path("sealed/part4/bakeoff")
@@ -87,6 +88,7 @@
     """Columns b < count from refit(b, ...), in order; workers > 1 runs the missing refits in a thread pool."""
     if workers < 1:
         raise ValueError("workers must be at least 1")
+    guard(workdir, "refit_*.npy", name=name, frame=frame, target=target, keys=keys, ab=ab)
     if workers == 1:
         paths = [refit(b, name, frame, target, keys, ab, workdir) for b in range(count)]
     else:
diff --git a/src/part4_outputs.py b/src/part4_outputs.py
--- a/src/part4_outputs.py
+++ b/src/part4_outputs.py
@@ -14,6 +14,7 @@
 from src import part4_tables as tb
 from src.dataset import DEPT_CODES
 from src.rlog import run_rscript
+from src.run_inputs import guard
 from src.themes import load_config
 
 N_ARGS = 8
@@ -75,6 +76,7 @@
     work.mkdir(parents=True, exist_ok=True)
     ab = fn.final_map(name, frame, p4.CORE, name in win["recalibrados"], work / "map")
     path = work / "final_p.npy"
+    guard(work, path.name, name=name, frame=frame, ab=ab)
     if not path.exists():
         p = fn.fit_full(name, frame, frame, p4.CORE, work / "final")
         np.save(path, p if ab == (0.0, 1.0) else pf.apply_map(p, ab))
diff --git a/src/part4_robust.py b/src/part4_robust.py
--- a/src/part4_robust.py
+++ b/src/part4_robust.py
@@ -15,6 +15,7 @@
 from src import part4_folds as pf
 from src import part4_outputs as po
 from src import part4_tables as tb
+from src.run_inputs import digest, guard
 
 N_IMP = 20
 N_ARGS = 10
@@ -49,6 +50,8 @@
     """All N_IMP prediction files, in order; workers > 1 runs the missing fits in a thread pool of that size."""
     if workers < 1:
         raise ValueError("workers must be at least 1")
+    files = [Path(cells_dir) / f"cells_b_{i:02d}.parquet" for i in range(N_IMP)] + [Path(p) for p in data]
+    guard(work / "b", "p_*.npy", files=[digest(f) for f in files], name=name, recalibrate=recalibrate)
     if workers == 1:
         return [b_prediction(i, cells_dir, data, name, recalibrate, work) for i in range(N_IMP)]
     with ThreadPoolExecutor(max_workers=workers) as pool:
diff --git a/src/spatial_refits.py b/src/spatial_refits.py
--- a/src/spatial_refits.py
+++ b/src/spatial_refits.py
@@ -11,6 +11,7 @@
 from src import part2 as p2
 from src import spatial as sp
 from src.rlog import RError
+from src.run_inputs import guard
 from src.themes import load_config
 
 N_MODELS = 10
@@ -74,6 +75,9 @@
     frame = p2.model_frame(pd.read_csv(data_csv), pd.read_csv(geo_csv), load_config(Path(themes_json)))
     drops = p2.subsets(sorted(frame["departamento"].unique().tolist()), p2.N_SUB, p2.DROP, p2.SEED)
     os.environ.update(dict.fromkeys(["OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS"], "1"))
+    for g, nb in graphs.items():
+        given = {"frame": frame, "neighbours": nb, "r_script": Path(r_script), "subsets": drops}
+        guard(Path(work_dir), f"{g}/*/*.*", f"{g}.inputs.json", **given)
     paths = run_all(frame, drops, graphs, p2.model_specs()[:N_MODELS], Path(r_script), Path(work_dir),
                     int(workers))
     print(json.dumps({"ajustes": len(paths), "fallidos": sum(p.suffix == ".fail" for p in paths)}))  # noqa: T201 - one result line
diff --git a/src/agent_loop.py b/src/agent_loop.py
--- a/src/agent_loop.py
+++ b/src/agent_loop.py
@@ -14,6 +14,7 @@
 from src.agent_check import check
 from src.agent_runtime import chat, parse_final, run_tool
 from src.agent_tools import connect
+from src.run_inputs import digest, guard
 
 VALIDATOR = jsonschema.Draft202012Validator(
     json.loads(Path("contracts/answer.schema.json").read_text(encoding="utf-8"))
@@ -148,6 +149,9 @@
     cfg |= yaml.safe_load(Path("config/agent_prompt.yaml").read_text(encoding="utf-8"))
     cfg["prompt"] = cfg["prompt"].replace("{catalog}", cfg["catalog"])
     out = Path(a.out)
+    tables = [digest(Path(t["path"])) for t in cfg["allowed_tables"]]
+    given = {"questions": Path(a.questions), "config": cfg, "tables": tables, "as_of": a.as_of}
+    guard(out.parent, out.name, f"{out.stem}.inputs.json", **given)
     done = (
         {json.loads(line)["answer"]["qid"] for line in out.read_text(encoding="utf-8").splitlines()}
         if out.exists()
diff --git a/src/summaries.py b/src/summaries.py
--- a/src/summaries.py
+++ b/src/summaries.py
@@ -28,7 +28,13 @@
 
 
 def per_department(pred: pd.DataFrame) -> pd.DataFrame:
-    """Mean absolute error in points per held-out department and model, with the department's municipality count."""
+    """Mean absolute error in points per held-out department and model, with the department's municipality count.
+
+    Raises ValueError on a missing count: the published predictions blank the hidden ones (D-35), and a mean that
+    skips them is another number.
+    """
+    if pred[["pred", "y", "n"]].isna().any(axis=None):
+        raise ValueError("per_department: a prediction or count is missing; run it on the complete predictions")
     err = pred.assign(error=(100 * (pred["pred"] - pred["y"] / pred["n"])).abs())
     wide = err.pivot_table(index="departamento", columns="modelo", values="error", aggfunc="mean")
     wide.columns.name = None
```

## Known pitfalls
- `guard` runs once, before any part is read or written, never inside a worker thread.
- A refused run must not change the record.

## How to work
- Create the new file first, then make each edit with the edit tool; never rewrite a whole existing file.
- Run commands from the current folder; don't `cd`.
- In the diff, the first character of each line (`+`, `-` or a space) is the diff's own mark, not part of the line.
  Lines starting with `diff`, `new file`, `---`, `+++` or `@@` are not part of a file.

## Rules
- Only create `src/run_inputs.py` and edit the seven files. Do not edit any test. Never install anything.
- Every file ends with a newline.
- After your last edit, run all of these again and stop only when that final run passes:
  `.venv/bin/python -m pytest -q tests/test_run_inputs.py tests/test_part4_bakeoff.py tests/test_part4_final.py tests/test_part4_outputs.py tests/test_part4_robust.py tests/test_spatial_refits.py tests/test_agent_loop.py tests/test_summaries.py && .venv/bin/ruff check src/run_inputs.py src/agent_loop.py src/part4_final.py && .venv/bin/python scripts/quality_ratchet.py`

Reference ran: whole suite, 1606 of 1606 passed (124 files, 2026-12-26).
