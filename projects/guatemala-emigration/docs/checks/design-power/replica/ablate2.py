"""The same search for boosting. Run: python ablate2.py worker."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import plain_errors  # noqa: F401 - a missing file gives one plain line
import sys,json,time,warnings
import proc as P, world as W, numpy as np
from scipy.stats import norm
warnings.filterwarnings('ignore'); wk=int(sys.argv[1]); T=W.SBZ+W.SW; ZD0=W.ZD.copy(); az0=W.az.copy(); CB0=W.CB.copy(); w0=W.weights
def white(r,rho,w1):
    B=np.eye(11)
    if w1 is not None: B=np.linalg.svd(np.vstack([W.SBZ@w1,W.SW@w1]))[2][2:].T
    e,V=np.linalg.eigh(B.T@T@B); B=B@V/np.sqrt(e); D=(1-rho)*W.SBZ-rho*W.SW
    for _ in range(5000):
        a,b=B@r.standard_normal(B.shape[1]),B@r.standard_normal(B.shape[1]); a/=np.sqrt(a@T@a); b/=np.sqrt(b@T@b); c=[b@D@b,2*a@D@b,a@D@a]; di=c[1]**2-4*c[0]*c[2]
        if di>0: w=a+b*((-c[1]+r.choice([-1,1])*np.sqrt(di))/(2*c[0])); return w/np.sqrt(w@T@w)
cells=[('normz0','line'),('both','line')]
base={}
for kind in('line','prod'): base[kind]=W.World(1.,kind,1.)
W.ZD=norm.ppf((np.arange(18)+.5)/18); nz=W.World(1.,'line',1.); nz0=W.World(1.,'line',0.); W.ZD=ZD0
class Split:                               # wraps a draw: X = department part x a + municipal part x b so that w.X has the required shares
    pass
for i in range(320):
    if i%4!=wk: continue
    for v,kind in cells:
        if v=='both' and i>=200: continue
        s=[2026,ord('B'),{'line':1,'prod':2}[kind],0 if v=='normz0' else 100,i]; r=np.random.default_rng(s); W.ZD,W.az,W.CB,W.weights=ZD0,az0,CB0,w0; wd=base[kind]
        if v in('white','both'): W.weights=white
        if v in('normz','normz0','both'): W.ZD=np.random.default_rng(s+[9]).standard_normal(18); wd=nz0 if v=='normz0' else nz
        if v=='noxz': W.az=0*az0
        if v=='split':
            N=266; Xb=(CB0@r.standard_normal((11,18))).T; Xw=(W.CW@r.standard_normal((11,N))).T; g=r.standard_normal(11); lv=wd.left(); vb,vw=wd.shares()
            f=wd.amp*(np.sqrt(vb/(g@W.SBZ@g))*(Xb@g)[W.DEP]+np.sqrt(vw/(g@W.SW@g))*(Xw@g)); z=ZD0[W.DEP]; ln=W.LM+W.LS*r.standard_normal(N); n=np.maximum(np.exp(ln),50).astype(int)
            k=r.binomial(n,W.expit(wd.mu+W.BETA*z+f+np.sqrt(lv[0])*r.standard_normal(18)[W.DEP]+np.sqrt(lv[1])*r.standard_normal(N)+wd.k*(ln-W.LM))); d=dict(z=z,X=Xb[W.DEP]+Xw+az0*z[:,None],dep=W.DEP,k=k,n=n)
        else: d=wd.draw(r)
        o=P.predict(d['z'],d['X'],d['dep'],d['dep'],d['k'],d['n'],'bd'); vv,m,h=P.verdict(o,d['k'],d['n'],d['dep'],np.random.default_rng(s+[1])); open(f'ab2_{wk}.jsonl','a').write(json.dumps(dict(c=v+' '+kind,i=i,v=vv,m=m))+'\n')
