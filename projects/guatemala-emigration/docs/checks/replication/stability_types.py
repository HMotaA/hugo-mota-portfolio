"""Second step: how much the median ARI of 200 refits moves by luck. Usage: python stability_types.py inputs.txt repo_folder"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

import sys,numpy as np; sys.path.insert(0,sys.argv[2])
from src import gmm_types as g
from sklearn.metrics import adjusted_rand_score as A
from multiprocessing import Pool
X=np.loadtxt(sys.argv[1])*np.sqrt(266/265)
L={k:g.fit_gmm(X,k,g.child_seed(0,k-1,9),20).predict(X) for k in range(2,9)}
def f(j):
  k,b=j; r=np.random.default_rng([k,b]); return A(L[k],g.fit_gmm(X[r.integers(0,266,266)],k,b,5).predict(X))
if __name__=="__main__":
  with Pool(5) as p:
    for k,B in [(2,4000)]+[(k,1000) for k in range(3,9)]:
      v=np.array(p.map(f,[(k,b) for b in range(B)],chunksize=20)); q=(v>=.8).mean()
      r=np.random.default_rng(0); m=np.median(r.choice(v,(5000,200)),axis=1)
      print(k,B,"median",round(np.median(v),3),"share>=.8",round(q,3),"P(200-refit median>=.8)",round((m>=.8).mean(),3),"95% range",np.quantile(m,[.025,.975]).round(2),flush=True)
