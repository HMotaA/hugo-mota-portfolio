"""Qwen4 reads every cell in the failing municipal columns (A1 step 4) with the judged module.

Chunks of 100; before each chunk ReelSaver must be idle (same guard as the coder runs), else stop:
the log makes the run resumable. usage: run_reads.py <repo dir> <log.jsonl>
"""
import subprocess
import sys
import time

import numpy as np

repo, log = sys.argv[1], sys.argv[2]
sys.path.insert(0, f"{repo}/tools/ine2002")
import vision_reader as vr  # noqa: E402

d = np.load("../doubtful_cells.npz")
items = {str(k): x for k, x in zip(d["keys"], d["x"])}
keys = list(items)
GUARD = f'source "{repo}/scripts/lms_guard.sh" && reelsaver_busy'
t0 = time.time()
for s in range(0, len(keys), 100):
    if subprocess.run(["bash", "-c", GUARD]).returncode == 0:
        print(f"ReelSaver busy at {s}: stopping; rerun to resume", flush=True)
        sys.exit(3)
    chunk = {k: items[k] for k in keys[s:s + 100]}
    vr.read_cells(chunk, log)
    print(f"{min(s + 100, len(keys))}/{len(keys)} {time.time() - t0:.0f}s", flush=True)
print("done", flush=True)
