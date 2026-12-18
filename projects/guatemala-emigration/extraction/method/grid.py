"""Rebuild a numeric table from Vision OCR boxes: rows by y, columns by clustering right edges of numbers."""
import re, sys, pathlib
NUM = re.compile(r"^-?[\d.,]+$")
CLASH_W = 3
def load(tsv):
    out=[]
    for ln in pathlib.Path(tsv).read_text().splitlines():
        p=ln.split("\t",4)
        if len(p)==5:
            x,y,w,h=map(float,p[:4]); out.append(dict(x=x,y=y,w=w,h=h,r=x+w,yc=y+h/2,t=p[4].strip()))
    return out
def split_tokens(obs):
    """Vision sometimes merges neighbouring cells ('8,948 96,848'); split by spaces, prorating x."""
    res=[]
    for o in obs:
        parts=o["t"].split()
        if len(parts)>1 and all(NUM.match(p) for p in parts):
            n=len(o["t"]); pos=0
            for p in parts:
                s=o["t"].index(p,pos); e=s+len(p); pos=e
                res.append(dict(o,x=o["x"]+o["w"]*s/n, r=o["x"]+o["w"]*e/n, t=p))
        else: res.append(o)
    return res
def group_rows(obs,tol):
    obs=sorted(obs,key=lambda o:o["yc"]); rows=[]; 
    for o in obs:
        if rows and abs(o["yc"]-rows[-1]["yc"])<=tol: rows[-1]["c"].append(o); rows[-1]["yc"]=sum(c["yc"] for c in rows[-1]["c"])/len(rows[-1]["c"])
        else: rows.append(dict(yc=o["yc"],c=[o]))
    return rows
def clashes(groups):
    """Pairs of tokens in one row whose x-extents overlap: two printed rows were merged."""
    c=0
    for r in groups:
        iv=sorted((o["x"],o["r"]) for o in r["c"])
        for (a0,a1),(b0,b1) in zip(iv,iv[1:]):
            if min(a1,b1)-max(a0,b0) > 0.3*min(a1-a0,b1-b0): c+=1
    return c
def split_merged(rows):
    """Split a row group when two numbers fall on the same column (two printed rows merged)."""
    out=[]
    for r in rows:
        nums=sorted([o for o in r["c"] if NUM.match(o["t"])],key=lambda o:o["r"])
        clash=any(abs(a["r"]-b["r"])<0.008 for a,b in zip(nums,nums[1:]))
        if not clash or len(r["c"])<2:
            out.append(r); continue
        cs=sorted(r["c"],key=lambda o:o["yc"])
        gaps=[(cs[i+1]["yc"]-cs[i]["yc"],i) for i in range(len(cs)-1)]
        g,i=max(gaps)
        a,b=cs[:i+1],cs[i+1:]
        for part in (a,b):
            out.extend(split_merged([dict(yc=sum(o["yc"] for o in part)/len(part),c=part)]))
    return out
def columns(nums,gap=0.012):
    rs=sorted(o["r"] for o in nums); cl=[[rs[0]]]
    for r in rs[1:]:
        (cl[-1].append(r) if r-cl[-1][-1]<gap else cl.append([r]))
    return [sum(c)/len(c) for c in cl if len(c)>=3]
def to_int(t):
    t=t.replace(".",",") 
    d=re.sub(r"[^\d-]","",t)
    return int(d) if re.fullmatch(r"-?\d+",d) else None
def table(tsv, y0=0.12, y1=0.95, tol=0.0045, label_max_x=0.2):
    obs=[o for o in split_tokens(load(tsv)) if y0<o["yc"]<y1]
    best=None
    for k in range(-40,41):
        sl=k*0.001
        for o in obs: o["yc"]=o["y0c"] if "y0c" in o else o["yc"]; o["y0c"]=o["yc"]; o["yc"]=o["y0c"]-sl*o["x"]
        g=group_rows([dict(o) for o in obs],tol)
        n=len(g)+CLASH_W*clashes(g)
        if best is None or n<best[0]: best=(n,sl)
    for o in obs: o["yc"]=o["y0c"]-best[1]*o["x"]
    nums=[o for o in obs if NUM.match(o["t"]) and o["x"]>label_max_x*0.6]
    cols=columns(nums)
    out=[]
    for r in (split_merged(group_rows(obs,tol)) if CLASH_W else group_rows(obs,tol)):
        lab=" ".join(o["t"] for o in sorted(r["c"],key=lambda o:o["x"]) if not NUM.match(o["t"]) and o["x"]<label_max_x)
        cells=[None]*len(cols)
        for o in r["c"]:
            if NUM.match(o["t"]) and o["x"]>label_max_x*0.6:
                j=min(range(len(cols)),key=lambda k:abs(cols[k]-o["r"]))
                if abs(cols[j]-o["r"])<0.015: cells[j]=to_int(o["t"])
        if lab and any(c is not None for c in cells): out.append(dict(label=lab,cells=cells,yc=r["yc"]))
    return cols,out,best[1]
if __name__=="__main__":
    cols,rows,_=table(sys.argv[1])
    print(len(cols),"cols",[round(c,3) for c in cols])
    for r in rows: print(f"{r['label'][:24]:24}", r["cells"])


def table_ref(tsv, refcols, y0=0.08, y1=0.97, tol=0.0045, label_max_x=0.2):
    """Like table(), but cells snap to known column right edges (with a per-page x shift)."""
    obs=[o for o in split_tokens(load(tsv)) if y0<o["yc"]<y1]
    nums=[o for o in obs if NUM.match(o["t"]) and o["x"]>label_max_x*0.6]
    best=None
    for k in range(-40,41):
        sh=k*0.001
        score=sum(1 for o in nums if min(abs(c+sh-o["r"]) for c in refcols)<0.006)
        if best is None or score>best[0]: best=(score,sh)
    cols=[c+best[1] for c in refcols]
    bs=None
    for k in range(-40,41):
        sl=k*0.001
        for o in obs: o.setdefault("y0c",o["yc"]); o["yc"]=o["y0c"]-sl*o["x"]
        n=len(group_rows([dict(o) for o in obs],tol))
        if bs is None or n<bs[0]: bs=(n,sl)
    for o in obs: o["yc"]=o["y0c"]-bs[1]*o["x"]
    out=[]
    for r in group_rows(obs,tol):
        lab=" ".join(o["t"] for o in sorted(r["c"],key=lambda o:o["x"]) if not NUM.match(o["t"]) and o["x"]<label_max_x)
        cells=[None]*len(cols)
        for o in r["c"]:
            if NUM.match(o["t"]) and o["x"]>label_max_x*0.6:
                j=min(range(len(cols)),key=lambda k:abs(cols[k]-o["r"]))
                if abs(cols[j]-o["r"])<0.012: cells[j]=to_int(o["t"])
        if lab and any(c is not None for c in cells): out.append(dict(label=lab,cells=cells,yc=r["yc"]))
    return cols,out,bs[1]
