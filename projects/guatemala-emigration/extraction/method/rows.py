import sys, pathlib
def rows(tsv, tol=0.0045):
    obs=[]
    for ln in pathlib.Path(tsv).read_text().splitlines():
        p=ln.split("\t",4)
        if len(p)<5: continue
        x,y,w,h=map(float,p[:4]); obs.append((y+h/2,x,p[4]))
    obs.sort()
    out=[];cur=[];cy=None
    for yc,x,t in obs:
        if cy is None or abs(yc-cy)<=tol: cur.append((x,t)); cy=yc if cy is None else (cy+yc)/2
        else: out.append(sorted(cur)); cur=[(x,t)]; cy=yc
    if cur: out.append(sorted(cur))
    return [" | ".join(t for _,t in r) for r in out]
if __name__=="__main__":
    for f in sys.argv[1:]:
        print(f"===== {pathlib.Path(f).stem}")
        print("\n".join(rows(f)))
