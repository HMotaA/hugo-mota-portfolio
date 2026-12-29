"""The 5 municipality rows lost by the row rebuild (method record, Claude-written; run from the OCR folder).

`rows()` gives a row entry per lost row (page, skew and columns of the row above); `ink_boxes()` places each
cell box on the middle of the three ink bands between the neighbouring rows. Gaps were filled by a straight-line
fit through the row's other boxes in read_lost_rows.py; the boxes used are records/lost_rows_boxes.json.
"""
import json
raw = json.load(open("muni_raw.json"))
GAPS = [("A7", "Santa Rosa", "Taxisco", 7), ("A4", "Baja Verapaz", "Rabinal", 1),
        ("D1", "Sololá", "Santa María Visitación", 1), ("D1", "Sololá", "Santa Catarina Ixtahuacán", 3),
        ("D1", "Sololá", "San Lucas Tolimán", 9)]   # inserted after existing row index


def rows():
    out = []
    for code, dept, label, after in GAPS:
        b = next(x for x in raw[code]["blocks"] if x["dept"] == dept)
        a, c = b["munis"][after], b["munis"][after + 1]
        out.append((code, dept, label, after, {"label": label, "cells": [None] * len(a["cells"]),
                    "yc": (a["yc"] + c["yc"]) / 2, "page": a["page"], "slope": a["slope"], "cols": a["cols"]}))
    return out


def ink_boxes(m, a, c, im, cell_box):
    """Per column: the box centred on the middle of the three ink bands between neighbour rows a and c."""
    import numpy as np
    W, H = im.size
    out = []
    for j in range(len(m["cells"])):
        ba, bc = cell_box(a, j), cell_box(c, j)
        x0, x1 = ba[0], ba[2]
        y0, y1 = (ba[1] + ba[3]) / 2 - 0.008, (bc[1] + bc[3]) / 2 + 0.008
        g = np.asarray(im.crop((int(x0 * W), int(y0 * H), int(x1 * W), int(y1 * H))).convert("L"))
        prof = (g < 140).sum(1) > 0
        runs, s = [], None
        for y, on in enumerate(list(prof) + [False]):
            if on and s is None:
                s = y
            if not on and s is not None:
                if runs and s - runs[-1][1] < 3:
                    runs[-1] = (runs[-1][0], y)
                else:
                    runs.append((s, y))
                s = None
        runs = [r for r in runs if r[1] - r[0] >= 10]
        if len(runs) != 3:
            out.append(None)
            continue
        ym = y0 + (runs[1][0] + runs[1][1]) / 2 / H
        out.append((x0, ym - 0.0092, x1, ym + 0.0092))
    return out
