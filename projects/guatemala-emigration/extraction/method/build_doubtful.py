"""Crops of every cell in a failing municipal column, keyed code|dept|i|j, priority-ordered."""
import json, ast
import numpy as np
from PIL import Image
from export_cells import cell_box, crop

v = json.load(open('muni_verified.json')); raw = json.load(open('muni_raw.json'))
items = []
for code, t in v.items():
    rb = {b['dept']: b for b in raw[code]['blocks']}
    for b in t['blocks']:
        r = rb[b['dept']]
        reads = ast.literal_eval(b['reads']) if isinstance(b['reads'], str) else (b['reads'] or {})
        for j, s in enumerate(b['colstat']):
            if not s.startswith('falla'):
                continue
            alts = reads.get(str(j), [])
            for i, row in enumerate(b['cells']):
                vals = {a[i] for a in alts if a[i] is not None} | ({row[j]} if row[j] is not None else set())
                pri = 0 if not vals else (1 if len(vals) > 1 else 2)
                m = r['munis'][i]
                items.append((pri, code, b['dept'], i, j, m['page'], m))
items.sort(key=lambda x: x[0])
ims = {}; keys = []; arr = []; pri = []
for p, code, dept, i, j, page, m in items:
    if page not in ims:
        ims[page] = Image.open(f'mh/png/p{page:03d}.png')
    keys.append(f'{code}|{dept}|{i}|{j}'); arr.append(crop(ims[page], cell_box(m, j))); pri.append(p)
np.savez_compressed('../doubtful_cells.npz', x=np.stack(arr), keys=np.array(keys), pri=np.array(pri))
print(len(keys), {k: pri.count(k) for k in (0, 1, 2)})
