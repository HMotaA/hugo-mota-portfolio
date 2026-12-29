"""Export crops of verified municipal cells (value known from an exact column sum) as test fixtures.
Crops are right-aligned on the column edge, padded to 40x180 white, uint8. Split by page: every 5th page is test."""
import json
import random
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, ".")
H_ROWS, W_COLS = 64, 150


def cell_box(m, j):
    cols = m["cols"]
    left = cols[j] - 0.05
    if j > 0:
        left = max(left, cols[j - 1] + 0.004)
    xc = (left + cols[j]) / 2
    yc = m["yc"] + m["slope"] * xc
    return left, yc - 0.0092, cols[j] + 0.004, yc + 0.0092


def crop(im, b):
    W, H = im.size
    c = np.asarray(im.crop((int(b[0] * W), int(b[1] * H), int(b[2] * W), int(b[3] * H))).convert("L"))
    out = np.full((H_ROWS, W_COLS), 255, np.uint8)
    h, w = min(c.shape[0], H_ROWS), min(c.shape[1], W_COLS)
    top = (H_ROWS - h) // 2
    out[top:top + h, W_COLS - w:] = c[:h, c.shape[1] - w:]  # keep right alignment
    return out


def main(dest, n_train=3000, n_test=1000, seed=7):
    raw = json.load(open("muni_raw.json"))
    ver = json.load(open("muni_verified.json"))
    items = []
    for code, t in ver.items():
        if code == "A12":
            continue
        rb = {b["dept"]: b for b in raw[code]["blocks"]}
        for b in t["blocks"]:
            r = rb.get(b["dept"])
            if r is None or len(r["munis"]) != len(b["cells"]):
                continue
            for j, st in enumerate(b["colstat"]):
                if st != "verificado":
                    continue
                for i, row in enumerate(b["cells"]):
                    v = row[j]
                    if isinstance(v, int) and v >= 0 and not b["status"][i][j]:
                        items.append((r["munis"][i]["page"], r["munis"][i], j, v))
    rng = random.Random(seed)
    rng.shuffle(items)
    pages = sorted({p for p, *_ in items})
    test_pages = set(pages[::5])
    tr = [x for x in items if x[0] not in test_pages][:n_train]
    te = [x for x in items if x[0] in test_pages][:n_test]
    ims = {}
    def arr(xs):
        imgs, vals, pgs = [], [], []
        for p, m, j, v in xs:
            if p not in ims:
                ims[p] = Image.open(f"mh/png/p{p:03d}.png")
            imgs.append(crop(ims[p], cell_box(m, j)))
            vals.append(v)
            pgs.append(p)
        return np.stack(imgs), np.array(vals, np.int64), np.array(pgs, np.int16)
    a = arr(tr)
    b = arr(te)
    np.savez_compressed(dest, train_x=a[0], train_y=a[1], train_page=a[2], test_x=b[0], test_y=b[1], test_page=b[2])
    print("items", len(items), "train", len(tr), "test", len(te), "test pages", len(test_pages))


if __name__ == "__main__":
    main(sys.argv[1])
