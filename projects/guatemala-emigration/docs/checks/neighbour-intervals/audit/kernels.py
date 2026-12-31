# Written by the cold auditor (another Claude agent), 2026-12-31. Changed here: only these lines and, in mysim.py, the path of the project.
import sys; from pathlib import Path; sys.path.insert(0,str(Path(__file__).resolve().parents[2])); import plain_errors
import numpy as np, mysim as m
m.setup(); G=m.G; n,y=G['n'],G['y']; I=np.eye(len(y))
for k,r in G['root'].items():
    K=r@r.T; print(k,'SD over the whole country (centred) for within-department SD .76: %.2f'%(.76*np.sqrt((np.trace(K)-K.mean()*len(K))/(len(K)-1))))
# neighbour kernels compared on the real data by the restricted likelihood of the same working values
names=[c for _,c in G['conds']]
from scipy import stats
for t in ('Geography','Urban','Earlier'):
    X=G['X'][t]; p=(y+.5)/(n+1); eta=np.log(p/(1-p)); s=np.array([.55,.8])
    for _ in range(15):
        mu=1/(1+np.exp(-eta)); w=n*mu*(1-mu); z=eta+(y-n*mu)/w; th,b,C,P,_=m.reml(z,1/w,X,[G['ZZ'],I],s); s=np.exp(th); eta=z-(P@z)/w
    for k,r in {'none':None,**G['root']}.items():
        Ks=[I,G['ZZ']]+([] if r is None else [r@r.T]); th,b,C,P,_=m.reml(z,1/w,X,Ks,[.5]*len(Ks))
        # minus twice log restricted likelihood
        V=np.diag(1/w)+sum(np.exp(2*a)*q for a,q in zip(th,Ks)); val=np.linalg.slogdet(V)[1]-np.linalg.slogdet(C)[1]+z@P@z
        own=[c for q,c in G['conds'] if q==t]
        print(t,k,'-2 log REML %.1f'%val,'sds',np.exp(th).round(2),{c:(round(b[1+i],2),round(C[1+i,1+i]**.5,2)) for i,c in enumerate(own)})
