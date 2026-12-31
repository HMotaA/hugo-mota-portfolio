import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

import sys; sys.dont_write_bytecode=True
sys.path.insert(0,"docs/checks/municipal-history")
import common as c, numpy as np, pandas as pd, falsify as f, statsmodels.api as sm
from src import predict_base as pb
E=pb.EARLIER
data,geo,cfg=c.inputs()
x=c.with_history(c.counts("any"))
gs=[pb.fold_frames(data,geo,cfg,g) for g in sorted(data.departamento.unique())]
def cv(cols,xx=x):
    e=[];base=[]
    for tr,te in gs:
        h=xx[["muni_2002",c.HIST]]
        tr,te=(t.merge(h,on="muni_2002") for t in (tr,te))
        A=tr[cols];m,s=A.mean(),A.std();tr=tr.copy();te=te.copy();tr[cols]=(A-m)/s;te[cols]=(te[cols]-m)/s
        p=c.glm(tr,te,cols);e+=list((100*(p.pred-te.y.to_numpy()/te.n.to_numpy())).abs())
    return round(np.mean(e),2)
print("h",cv([c.HIST]))
for v in pb.INPUTS: print("h+",v,cv([c.HIST,v]))
print("h+all linear",cv([c.HIST,*pb.INPUTS]),"all linear no h",cv(list(pb.INPUTS)))
q=x.y/x.n;print("sampling floor MAE approx",(100*np.sqrt(q*(1-q)/x.n)*.798).mean().round(2))
# urban coefficient vs reliability of history (within-dept OLS on logits)
d=x.merge(data[["muni_2002","a1__urbana","a1__poblacion_total","hogares","a3__poblacion_locales_particulares","b1__total_hogares"]],on="muni_2002")
d["u"]=d.a1__urbana/d.a1__poblacion_total;d["size"]=d.a3__poblacion_locales_particulares/d.b1__total_hogares
d["Y"]=pb.emp_logit(d.y,d.n)
w=lambda s:s-s.groupby(d.departamento).transform("mean")
U=w(d.u)/d.u.std();H=w(d[c.HIST]);Y=w(d.Y);S=w(d["size"])/d["size"].std()
fit=lambda *a:sm.OLS(Y,np.column_stack(a)).fit().params.round(3)
print("urban alone",fit(U),"urban,hist",fit(U,H),"urban,hist,hhsize",fit(U,H,S),"hist,hhsize",fit(H,S))
ev=(1/(d.k+.5)+1/(d.n-d.k+.5)).mean();print("reliability of history",round(1-ev/(H.var()),2))
M=np.column_stack([U,H]);XX=M.T@M;XX[1,1]-=ev*(len(d)-18);print("urban,hist corrected for sampling noise",np.linalg.solve(XX,M.T@Y).round(3))
for r in (.8,.7,.6,.5):
    XX=M.T@M;XX[1,1]*=r;print("  if reliability",r,np.linalg.solve(XX,M.T@Y).round(3))
# where harsh must be to match
xx=x.merge(data[["muni_2002",E]],on="muni_2002")
for s in (1.1,1.2,1.3,1.4):
  f.SETTINGS["t"]=(s,.25,0,0);G=[]
  for i in range(60):
    z=f.simulate(xx,"t",np.random.default_rng([8,i]));p=c.fold_glms(z,{"b":[E],"h":[c.HIST]});p["e"]=(100*(p.pred-p.y/p.n)).abs();m=p.groupby("modelo").e.mean();G.append(m.b-m.h)
  lo,hi=1/(1+np.exp(1.645*s)),1/(1+np.exp(-1.645*s));print("s",s,"reports",round(lo,2),round(hi,2),"gain med,97.5",np.quantile(G,[.5,.975]).round(2))
