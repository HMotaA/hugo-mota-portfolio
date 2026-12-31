# Written by the cold auditor (another Claude agent), 2026-12-31. Changed here: only these lines and, in mysim.py, the path of the project.
# Exploratory, computed after. Model A on the real data with the neighbour kernel swapped: A's graph (icar), exp(-d/50 km), exp(-d/150 km).
import sys; from pathlib import Path; sys.path.insert(0,str(Path(__file__).resolve().parents[2])); import plain_errors
import csv,numpy as np,mysim as m
from scipy import stats
m.setup(); G=m.G; base=G['K']; rows=[]
for k in ('icar','exp50','exp150'):
    G['K']=base if k=='icar' else G['root'][k]@G['root'][k].T
    e,s,d=m.analyse(G['y']); p=2*stats.t.sf(abs(e/s),d); o=np.argsort(p); h=np.empty(12)
    h[o]=np.minimum(1,np.maximum.accumulate(p[o]*np.arange(12,0,-1))); q=stats.t.ppf(.975,d)*s
    for i,(_,c) in enumerate(G['conds']): rows.append([k,c]+[round(float(x),4) for x in (e[i],e[i]-q[i],e[i]+q[i],s[i],d[i],p[i],h[i])])
with open('real_kernels.csv','w',newline='') as f:
    w=csv.writer(f,lineterminator='\n'); w.writerow('kernel condition estimate low high se df p holm'.split()); w.writerows(rows)
