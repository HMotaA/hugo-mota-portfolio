import sys
sys.path.insert(0, ".")
import tile_ocr
xs = ((0, .30), (.24, .56), (.50, .80), (.74, 1.0))
ys = tuple((max(0, k/8-0.03), min(1, (k+1)/8+0.03)) for k in range(8))
for png in sys.argv[1:]:
    tile_ocr.tiles(png, png.replace("/png/", "/t3/").replace(".png", ".tsv"), xs=xs, ys=ys)
