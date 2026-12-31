"""Page-resampled intervals of the column check (docs/results-extraction.md section 3). Run from the project root."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

import json, io, contextlib, tempfile
import numpy as np
sys.path.insert(0, ".")
import scripts.m1_score as m
from src import eval_extraction as ev

t = tempfile.mkdtemp()
with contextlib.redirect_stdout(io.StringIO()):
    try:
        m.main([t])
    except SystemExit:
        pass
page = {r["cell_id"]: r["page"] for r in map(json.loads, open("data/cells/index.jsonl"))}
for s in ("columns_test", "columns_validation"):
    C = [json.loads(l) for l in open(f"data/eval/{s}.jsonl")]
    a = np.array(
        [
            ev.column_accepted(c["cell_ids"], {r: m.VOTE_READS.get(r, {}) for r in ev.VOTERS}, c["printed_check"])
            for c in C
        ],
        float,
    )
    pg = np.array([page[c["cell_ids"][0]] for c in C])
    U = np.unique(pg)
    S = np.array([a[pg == u].sum() for u in U])
    N = np.array([(pg == u).sum() for u in U])
    i = np.random.default_rng(20261213).integers(0, len(U), (2000, len(U)))
    q = np.percentile(S[i].sum(1) / N[i].sum(1), [2.5, 97.5])
    print(s, a.sum(), len(a), len(U), "pages", q.round(3))
