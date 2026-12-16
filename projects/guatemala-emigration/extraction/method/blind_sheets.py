import json, numpy as np
from PIL import Image, ImageDraw
d = np.load('ine2002_cells.npz')
keys = [int(json.loads(l)['key']) for l in open('vision_heldout.jsonl')]
json.dump(keys, open('blind/keys.json', 'w'))
S, COLS, ROWS = 2, 3, 6
per = COLS * ROWS
for s in range(0, len(keys), per):
    sheet = Image.new('L', (COLS * (150*S + 60), ROWS * (64*S + 10)), 255)
    dr = ImageDraw.Draw(sheet)
    for i, k in enumerate(keys[s:s+per]):
        c, r = i % COLS, i // COLS
        x, y = c * (150*S + 60), r * (64*S + 10)
        dr.text((x + 4, y + 50), f'#{s+i}', fill=0)
        im = Image.fromarray(d['test_x'][k]).resize((150*S, 64*S), Image.LANCZOS)
        sheet.paste(im, (x + 55, y))
        dr.rectangle([x + 55, y, x + 55 + 150*S - 1, y + 64*S - 1], outline=160)
    sheet.save(f'blind/sheet_{s//per:02d}.png')
print('sheets', (len(keys) + per - 1)//per)
