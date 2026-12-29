"""Qwen4 reads every cell crop (run 2: crops scaled to fit; run 1 clipped wide numbers, kept as qwen_a3_run1_clipped.jsonl) of the page-89 screenshot with the judged vision_reader (resumable; ReelSaver guard)."""
import json
import subprocess
import sys

from PIL import Image

repo, LOG = sys.argv[1], sys.argv[2]
sys.path[:0] = ["../../ocr", f"{repo}/tools/ine2002"]
import vision_reader as vr  # noqa: E402
import numpy as np  # noqa: E402

H_ROWS, W_COLS = 64, 150  # the canvas vision_reader was tested on (export_cells.crop)


def fit_crop(im, b):
    """Cell crop scaled down to fit the 64x150 canvas, right-aligned (export_cells.crop clips wide numbers)."""
    W, H = im.size
    c = im.crop((int(b[0] * W), int(b[1] * H), int(b[2] * W), int(b[3] * H))).convert("L")
    f = min(1.0, W_COLS / c.width, H_ROWS / c.height)
    c = np.asarray(c.resize((max(1, round(c.width * f)), max(1, round(c.height * f))), Image.LANCZOS))
    out = np.full((H_ROWS, W_COLS), 255, np.uint8)
    top = (H_ROWS - c.shape[0]) // 2
    out[top:top + c.shape[0], W_COLS - c.shape[1]:] = c
    return out



im = Image.open("p89x2.png")
B = json.load(open("boxes.json"))["boxes"]
items = {k: fit_crop(im, b) for k, b in B.items()}
keys = list(items)
GUARD = f'source "{repo}/scripts/lms_guard.sh" && reelsaver_busy'
for s in range(0, len(keys), 100):
    if subprocess.run(["bash", "-c", GUARD]).returncode == 0:
        print(f"ReelSaver busy at {s}; rerun to resume", flush=True)
        sys.exit(3)
    vr.read_cells({k: items[k] for k in keys[s:s + 100]}, LOG)
    print(f"{min(s + 100, len(keys))}/{len(keys)}", flush=True)
print("done", flush=True)
