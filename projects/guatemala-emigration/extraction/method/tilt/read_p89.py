"""Re-read the doubtful page-89 cells in their per-row boxes on both screenshots: Vision, then Qwen4.
usage (from the scratch folder): python3 tilt/read_p89.py <repo dir> [vision|qwen]"""
import json
import subprocess
import sys

from PIL import Image

sys.path[:0] = ["ocr", "tilt", f"{sys.argv[1]}/tools/ine2002"]
from repair import to_num  # noqa: E402

B = json.load(open("tilt/boxes_p89.json"))
if sys.argv[2] == "vision":
    V = {}
    for d in ("rec/a3", "rec/a3/top"):
        items = [(k, v[d][:4]) for k, v in B.items() if d in v]
        inp = "\n".join(f"{k.replace(' ', '_')} " + " ".join(f"{x:.4f}" for x in b) for k, b in items)
        out = subprocess.run(["ocr/cellocr2", f"{d}/p89x2.png"], input=inp, capture_output=True, text=True).stdout
        for ln in out.splitlines():
            k, ink, t = (ln.split("\t", 2) + ["", ""])[:3]
            v = to_num(t)
            V.setdefault(k.replace("_", " "), {})[d] = v
    json.dump(V, open("tilt/vision_p89.json", "w"), ensure_ascii=False)
    print("vision", len(V), sum(any(x is not None for x in v.values()) for v in V.values()))
else:
    import vision_reader as vr
    from read_tilt_crop import fit_crop
    for d in ("rec/a3", "rec/a3/top"):
        im = Image.open(f"{d}/p89x2.png")
        crops = {k: fit_crop(im, v[d][:4]) for k, v in B.items() if d in v}
        vr.read_cells(crops, f"tilt/qwen_p89_{d.split('/')[-1]}.jsonl")
    print("qwen done")
