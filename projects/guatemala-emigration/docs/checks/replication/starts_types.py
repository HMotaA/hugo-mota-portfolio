"""Second step: does 20 starts find the best k = 3 mixture? scikit-learn only. Usage: python starts_types.py inputs.txt"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

import sys,numpy as np; from sklearn.mixture import GaussianMixture as G
X=np.loadtxt(sys.argv[1])*np.sqrt(266/265)
F=[G(3,covariance_type="diag",reg_covar=1e-6,max_iter=1000,tol=1e-6,random_state=s).fit(X) for s in range(1000)]
b=np.array([f.bic(X) for f in F]); print(np.unique(b.round(0),return_counts=True)); f=F[int(b.argmin())]
print("best",b.min().round(1),"sizes",np.bincount(f.predict(X)),"smallest variance",f.covariances_.min(),"converged",f.converged_)
