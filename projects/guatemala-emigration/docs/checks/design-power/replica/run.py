"""Runner: python run.py out.jsonl worker nworkers R0 R1 world cells... ; resumable."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import plain_errors  # noqa: F401 - a missing file gives one plain line
import sys,json,os,time,warnings
import proc as P, world as W, numpy as np
warnings.filterwarnings('ignore')
out,wk,nw,r0,r1,wd=sys.argv[1],*map(int,sys.argv[2:6]),sys.argv[6]; cells=sys.argv[7:]; fac=json.load(open('factor.json'))[wd]
done=set()
if os.path.exists(out): done={(j['w'],j['c'],j['i']) for j in map(json.loads,open(out))}
ws={}
for c in cells:
    kind,g=c.split(':')[:2]; ws[c]=W.World(fac,'line' if kind in('line','rand') else kind,float(g)) if kind!='pair' else None
C0=['line:0','rand:0','line:0.5','line:1','line:1.5','prod:1','rand:1']
for i in range(r0,r1):
    if i%nw!=wk: continue
    for c in cells:
        if (wd,c,i) in done: continue
        kind,g=c.split(':')[:2]; t=time.time(); s=[2026,ord(wd),{'line':1,'rand':1,'prod':2}[kind],int(100*float(g)),i]
        d=ws[c].draw(np.random.default_rng(s)); r=np.random.default_rng(s+[1]); k,n=d['k'],d['n']
        fold=d['dep'] if kind!='rand' else (lambda q:q)(np.random.default_rng(s+[2]).permutation(266)%18)
        o=P.predict(d['z'],d['X'],d['dep'],fold,k,n); y=k/n
        ex={'orz':100*abs(d['oracle_z']-y),'orx':100*abs(d['oracle_x']-y)}
        v,m,h=P.verdict(o,k,n,d['dep'],r,extra=ex); j=dict(w=wd,c=c,i=i,v=v,m=m,h=h)
        if kind=='rand': j['vm']=P.verdict(o,k,n,np.arange(266),r)[0]
        j['t']=round(time.time()-t,1); open(out,'a').write(json.dumps(j)+'\n')
