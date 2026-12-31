"""Quick checks and timing. Run: python check.py."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import plain_errors  # noqa: F401 - a missing file gives one plain line
import sys,time,subprocess,os,warnings
import proc as P, world as W, numpy as np
warnings.filterwarnings('ignore')
w=W.World(1.); print('B mu,k',w.mu,w.k,'known-z MAE',w.truth(0),w.known_b,'median share',w.medp)
def bm(w,R,s): 
    a=[]
    for i in range(R):
        d=w.draw(np.random.default_rng([s,i])); o=P.predict(d['z'],d['X'],d['dep'],d['dep'],d['k'],d['n'],'ab'); y=d['k']/d['n']; a.append([100*abs(o[m]-y).mean() for m in 'ab']+[np.average(100*abs(o[m]-y),weights=d['n']) for m in 'ab']+[100*np.median(y),100*y.mean(),100*d['k'].sum()/d['n'].sum()])
    a=np.array(a); return a.mean(0),a.std(0)
print('factor 1: MAE a,b, hh a,b, median, mean, rate',*[x.round(2) for x in bm(w,400,1)])
for g in (.5,1.,1.5):
    t=time.time(); v=W.World(1.,'line',g); print(g,'amp',v.amp,'left',v.left(),'ceil',v.ceiling,time.time()-t)
v=W.World(1.,'line',1.); d=v.draw(np.random.default_rng(3))
for m in 'cdef':
    t=time.time(); o=P.predict(d['z'],d['X'],d['dep'],d['dep'],d['k'],d['n'],m); y=d['k']/d['n']; print(m,100*abs(o[m]-y).mean(),'sec',round(time.time()-t,2))
