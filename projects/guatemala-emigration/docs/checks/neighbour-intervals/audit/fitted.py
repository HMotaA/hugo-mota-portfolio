# Written by the cold auditor (another Claude agent), 2026-12-31. Changed here: only these lines and, in mysim.py, the path of the project.
# same analysis, worlds drawn with the SDs that the real data give for each kernel (Geography model, kernels.py): municipality, department, map
import sys; from pathlib import Path; sys.path.insert(0,str(Path(__file__).resolve().parents[2])); import plain_errors
import sys,time,numpy as np,mysim as m
from multiprocessing import Pool
S={'exp50':(.49,.40,.69),'exp150':(.52,.33,.70)}
def one(j):
    w,k=j;G=m.G;f=G['f'];rng=np.random.default_rng([778,{'exp50':2,'exp150':3}[w],k]);a,b,c=S[w];q=G['Z'].shape[1]
    eta=G['mu']+b*rng.normal(size=q)[G['code']]+a*rng.normal(size=len(f))+c*G['root'][w]@rng.normal(size=len(f))
    for _,x in G['conds']:
        if x!=m.EARLIER: eta=eta+.17/np.sqrt(3)*rng.standard_t(3,size=q)[G['code']]*f[x].to_numpy(float)
    y=rng.binomial(G['n'].astype(int),1/(1+np.exp(-eta))).astype(float)
    return (w,)+m.analyse(y)
if __name__=='__main__':
    from scipy import stats
    t=time.time();res=[]
    with Pool(6,m.setup) as p:
        for r in p.imap_unordered(one,[(w,k) for k in range(3000) for w in S]):
            res.append(r)
            if time.time()-t>480: p.terminate();break
    m.setup();names=[c for _,c in m.G['conds']]
    for w in S:
        P=np.array([2*stats.t.sf(abs(a/b),d) for q,a,b,d in res if q==w]);h=P.min(1)<=.05/12;ci=stats.binomtest(int(h.sum()),len(h)).proportion_ci(method='wilson')
        print(w,len(h),'Holm any false %.1f (%.1f-%.1f)'%(100*h.mean(),100*ci.low,100*ci.high),{c:round(float(100*x),1) for c,x in zip(names,(P<=.05).mean(0))})
