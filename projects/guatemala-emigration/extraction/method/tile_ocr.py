"""OCR a page in overlapping tiles and merge boxes back to page coordinates."""
import subprocess, sys, tempfile, os
from PIL import Image
def tiles(png, out_tsv, xs=((0, .42), (.36, .72), (.66, 1.0)), ys=((0, .55), (.45, 1.0))):
    im = Image.open(png); W, H = im.size; boxes = []
    with tempfile.TemporaryDirectory() as d:
        for (x0, x1) in xs:
            for (y0, y1) in ys:
                f = os.path.join(d, "t.png"); im.crop((int(x0*W), int(y0*H), int(x1*W), int(y1*H))).save(f)
                for ln in subprocess.run(["./ocr", f], capture_output=True, text=True).stdout.splitlines():
                    p = ln.split("\t", 4)
                    if len(p) < 5: continue
                    x, y, w, h = map(float, p[:4])
                    X, Y, Wd, Hd = x0 + x*(x1-x0), y0 + y*(y1-y0), w*(x1-x0), h*(y1-y0)
                    # keep a box only if its centre lies in this tile's core (avoid duplicates from overlaps)
                    cx, cy = X + Wd/2, Y + Hd/2
                    core_x = (x0 + (0.03 if x0 > 0 else 0), x1 - (0.03 if x1 < 1 else 0))
                    core_y = (y0 + (0.03 if y0 > 0 else 0), y1 - (0.03 if y1 < 1 else 0))
                    if core_x[0] <= cx < core_x[1] and core_y[0] <= cy < core_y[1]:
                        boxes.append(f"{X:.4f}\t{Y:.4f}\t{Wd:.4f}\t{Hd:.4f}\t{p[4]}")
    open(out_tsv, "w").write("\n".join(boxes) + "\n")
if __name__ == "__main__":
    for png in sys.argv[1:]:
        tiles(png, png.replace("/png/", "/tt/").replace(".png", ".tsv"))
