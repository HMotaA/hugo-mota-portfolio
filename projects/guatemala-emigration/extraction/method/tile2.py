import sys
sys.path.insert(0, ".")
import tile_ocr
ys = tuple((max(0, k/6-0.03), min(1, (k+1)/6+0.03)) for k in range(6))
for png in sys.argv[1:]:
    tile_ocr.tiles(png, png.replace("/png/", "/t2/").replace(".png", ".tsv"), ys=ys)
