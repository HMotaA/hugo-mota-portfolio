"""Calibrate the spread to the published error of 3.45. Run: python calib.py."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import plain_errors  # noqa: F401 - a missing file gives one plain line
import world as W, proc as P, numpy as np, json
from scipy.optimize import brentq
def b(fac,R=3000):
    w=W.World(fac); out=[]
    for i in range(R):
        d=w.draw(np.random.default_rng([7,i])); o=P.predict(d['z'],d['X'],d['dep'],d['dep'],d['k'],d['n'],'ab'); y=d['k']/d['n']; e=[100*abs(o[m]-y) for m in 'ab']
        out.append([e[0].mean(),e[1].mean(),np.average(e[0],weights=d['n']),np.average(e[1],weights=d['n']),100*np.median(y),100*y.mean(),100*d['k'].sum()/d['n'].sum()])
    return np.array(out)
pub=dict(mae_a=4.00,mae_b=3.45,hh_a=3.39,hh_b=2.95,median=3.26,mean=5.29,rate=3.83); res={}
xs=[1.,.92,.85]; ys=[]
for f in xs: a=b(f); ys.append(a[:,1].mean()); print(f,a.mean(0).round(3))
fac=float(np.interp(3.45,ys[::-1],xs[::-1])); print('factor',fac)
for nm,f in (('A',fac),('B',1.)):
    a=b(f); print(nm,round(f,4)); 
    for j,(k,v) in enumerate(pub.items()): print('  ',k,'published',v,'sim mean %.2f, 5-95%% %.2f-%.2f, pct of published %.0f'%(a[:,j].mean(),*np.quantile(a[:,j],[.05,.95]),100*(a[:,j]<v).mean()))
# planted 2 points: the predictor with the true coefficients through the scoring
w=W.World(1.,'line',2.); g=[];ps=[]
for i in range(1000):
    r=np.random.default_rng([8,i]); d=w.draw(r); v,_,_=P.verdict({'b':d['oracle_z'],'x':d['oracle_x']},d['k'],d['n'],d['dep'],r); g.append(v['x'][0]); ps.append(v['x'][0]>=.5 and v['x'][1]>0)
print('planted 2.0: mean %.3f se %.3f, passes %.3f'%(np.mean(g),np.std(g)/1000**.5,np.mean(ps)))
json.dump({'A':fac,'B':1.},open('factor.json','w'))
