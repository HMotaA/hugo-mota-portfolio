"""Re-read the doubtful cells (ordinary pages) in their per-row tilt boxes: Vision (cellocr2) then Qwen4.
usage (from scratch/ocr): python3 ../tilt/read_tilt.py <repo dir> [vision|qwen]"""
import json
import subprocess
import sys

import numpy as np
from PIL import Image

sys.path[:0] = [".", f"{sys.argv[1]}/tools/ine2002"]
from repair import to_num  # noqa: E402

H_ROWS, W_COLS = 64, 150
B = json.load(open("../manual2/d1_boxes.json"))


def fit_crop(im, b):
    """Cell crop scaled down to fit the 64x150 canvas, right-aligned."""
    W, H = im.size
    c = im.crop((int(b[0] * W), int(b[1] * H), int(b[2] * W), int(b[3] * H))).convert("L")
    f = min(1.0, W_COLS / c.width, H_ROWS / c.height)
    c = np.asarray(c.resize((max(1, round(c.width * f)), max(1, round(c.height * f))), Image.LANCZOS))
    out = np.full((H_ROWS, W_COLS), 255, np.uint8)
    top = (H_ROWS - c.shape[0]) // 2
    out[top:top + c.shape[0], W_COLS - c.shape[1]:] = c
    return out


if sys.argv[2] == "vision":
    jobs = {}
    for k, (p, *b, _how) in B.items():
        jobs.setdefault(p, []).append((k, b))
    V = {}
    for p, items in jobs.items():
        inp = "\n".join(f"{k.replace(' ', '_')} " + " ".join(f"{v:.4f}" for v in b) for k, b in items)
        out = subprocess.run(["./cellocr2", f"mh/png/p{p:03d}.png"], input=inp, capture_output=True,
                             text=True).stdout
        for ln in out.splitlines():
            k, ink, t = (ln.split("\t", 2) + ["", ""])[:3]
            v = to_num(t)
            V[k.replace("_", " ")] = 0 if v is None and ink.isdigit() and int(ink) < 40 else v
    json.dump(V, open("../manual2/d1_vision.json", "w"), ensure_ascii=False)
    print("vision", len(V), sum(v is not None for v in V.values()))
else:
    import vision_reader as vr
    ims, crops = {}, {}
    for k, (p, *b, _how) in B.items():
        if p not in ims:
            ims[p] = Image.open(f"mh/png/p{p:03d}.png")
        crops[k] = fit_crop(ims[p], b)
    vr.read_cells(crops, "../manual2/d1_qwen.jsonl")
    print("qwen done")
