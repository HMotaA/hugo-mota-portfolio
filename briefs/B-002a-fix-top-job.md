# Brief B-002a: fix `top_job` in the clustering report

## Problem
In `spike/src/clustering.py`, `run_pilot` sets `top_job` with
`str(cluster_rows["job"].value_counts().iloc[0])`. That is the **count** of the most common job
(e.g. "2437"), not the job **name** (e.g. "admin."). A new test,
`test_run_pilot_cluster_values_are_real_categories`, now fails because of this.

## Fix
Use the job name: `str(cluster_rows["job"].mode().iloc[0])`, or the first label of
`value_counts().index`. Change nothing else.

## Rules
- Only edit `spike/src/clustering.py`. Do not edit tests or any other file.
- Run `.venv/bin/python -m pytest spike/tests -q` and `.venv/bin/ruff check spike`; both must pass.
