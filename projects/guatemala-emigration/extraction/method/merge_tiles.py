"""Union of two tilings: add a t3 box only where no t2 box already covers its centre."""
import glob, os
for f in glob.glob("mh/t2/*.tsv"):
    a = [l.split("\t", 4) for l in open(f).read().splitlines() if l.count("\t") >= 4]
    g = f.replace("/t2/", "/t3/")
    b = [l.split("\t", 4) for l in open(g).read().splitlines() if l.count("\t") >= 4] if os.path.exists(g) else []
    boxes = [tuple(map(float, x[:4])) for x in a]
    out = ["\t".join(x) for x in a]
    for x in b:
        X, Y, W, H = map(float, x[:4]); cx, cy = X + W/2, Y + H/2
        if not any(bx <= cx <= bx + bw and by <= cy <= by + bh for bx, by, bw, bh in boxes):
            out.append("\t".join(x))
    open(f.replace("/t2/", "/tm/"), "w").write("\n".join(out) + "\n")
