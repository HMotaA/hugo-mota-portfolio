"""Input moments only. Outcome columns are never loaded."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import plain_errors  # noqa: F401 - a missing file gives one plain line
import json, sys, os
import numpy as np, pandas as pd
P=str(Path(__file__).resolve().parents[4])+'/'
cfg=json.load(open(P+'config/themes.json'))['themes']
Z='emig_previa_1992_2002_pct'
allc=pd.read_csv(P+'data/derived/dataset_dev.csv',nrows=0).columns
bad=[c for c in allc if c.startswith('hogares_') or c.startswith('emigrantes')]
d=pd.read_csv(P+'data/derived/dataset_dev.csv',usecols=[c for c in allc if c not in bad])
g=pd.read_csv(P+'data/derived/geo_2002.csv',usecols=['muni_2002','dist_capital_km','dist_frontera_mx_km'])
d=d.merge(g,on='muni_2002')
cols={}
for t,s in cfg.items():
    sh=np.column_stack([d[v['num']].sum(axis=1)/d[v['den']] for v in s['shares'].values()]); nm=list(s['shares'])
    if s['method']=='pc1':
        zz=(sh-sh.mean(0))/sh.std(0); w,V=np.linalg.eigh(zz.T@zz); v=V[:,-1]; v=v*np.sign(v[nm.index(s['anchor'])])
        cols[t]=zz@v
    else:
        for j,n in enumerate(nm): cols[t+'__'+n]=sh[:,j]
cols['cap']=d.dist_capital_km; cols['mx']=d.dist_frontera_mx_km
X=pd.DataFrame(cols); assert X.shape==(266,11),X.shape
X=(X-X.mean())/X.std(ddof=0); dep=d.departamento.to_numpy()
M=X.groupby(dep).mean(); W=X-M.loc[dep].to_numpy()
deps=M.index.tolist(); nm=[int((dep==k).sum()) for k in deps]
z=d[Z]; z=(z-z.mean())/z.std(ddof=0); zd=[float(z[dep==k].iloc[0]) for k in deps]
Sw=W.T.to_numpy()@W.to_numpy()/(266-18)
Dz=np.column_stack([zd,M]); sb=np.cov(Dz.T)                      # department means, raw
sb[1:,1:]-=Sw*np.mean(1/np.array(nm))                             # noise of the means taken out
w,V=np.linalg.eigh(sb); sb=(V*np.clip(w,1e-4,None))@V.T
ln=np.log(d.hogares)
json.dump(dict(names=list(X),sizes=nm,z=zd,Sw=Sw.tolist(),Sb=sb.tolist(),logn_mean=float(ln.mean()),logn_sd=float(ln.std()),
  logn_dep_share=float(ln.groupby(dep).transform('mean').var()/ln.var())),open('moments.json','w'))
print(nm,np.round(zd,2)); print('logn',ln.mean(),ln.std(),ln.skew()); print('between share',dict(zip(X,np.round(np.diag(sb)[1:]/(np.diag(sb)[1:]+np.diag(Sw)),2))))
print('corr z',np.round(sb[0,1:]/np.sqrt(sb[0,0]*np.diag(sb)[1:]),2))
