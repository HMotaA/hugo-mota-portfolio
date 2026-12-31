"""My own EM (numpy only, no scikit-learn) for a two-type diagonal mixture on the 11 published inputs. Aggregates only."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import plain_errors  # noqa: E402, F401 - a missing file or argument is told in one line

import sys; sys.path[:0]=['.']
import numpy as np, pandas as pd
from src.part4_data import municipal_inputs
from src.themes import load_config
from src.types_muni import INPUTS
data, geo = pd.read_csv("data/derived/dataset_dev.csv"), pd.read_csv("data/derived/geo_2002.csv")
f = municipal_inputs(data, geo, load_config(Path("config/themes.json")), pd.Series(True, index=data.index))
x = f[INPUTS].to_numpy(float); x = (x-x.mean(0))/x.std(0); n,d = x.shape
def em(r, floor):
    old=-np.inf
    for _ in range(5000):
        w=r.sum(0); m=(r.T@x)/w[:,None]; v=np.stack([(r[:,k]@((x-m[k])**2))/w[k] for k in range(2)])
        v=np.maximum(v,floor)
        lp=np.log(w/n)-.5*((x[:,None,:]-m)**2/v+np.log(2*np.pi*v)).sum(2)
        t=np.logaddexp(lp[:,0],lp[:,1]); ll=t.sum(); r=np.exp(lp-t[:,None])
        if ll-old<1e-9: break
        old=ll
    return ll, r.argmax(1), v.min()
rng=np.random.default_rng(1); pub=pd.read_csv("reports/tipos_municipios/asignacion.csv"); pub=pub[pub.muestra=="desarrollo"].set_index("muni_2002").tipo.reindex(f["muni_2002"] if "muni_2002" in f else data["muni_2002"]).to_numpy()
r0=np.stack([(pub==1),(pub==2)],1).astype(float); print("from the published split:", [round(float(a),2) if np.ndim(a)==0 else np.bincount(a).tolist() for a in em(r0,1e-6)])
from sklearn.metrics import adjusted_rand_score as ari
y=pd.read_csv("reports/part2_models.csv", nrows=1)
for floor in (1e-6,1e-3,1e-2):
    res=[]
    for s in range(400):
        c=x[rng.choice(n,2,replace=False)]; z=((x[:,None]-c)**2).sum(2); r=np.where(z==z.min(1,keepdims=True),.9,.1)
        res.append(em(r,floor))
    lls=np.array([a[0] for a in res]); b=res[int(lls.argmax())]
    ys=data["hogares_pei1"] if "hogares_pei1" in data else None
    print("floor",floor,"best",round(b[0],2),"sizes",np.bincount(b[1]).tolist(),"min var",round(float(b[2]),4),"ARI with published",round(ari(pub,b[1]),2),"starts reaching it",int((lls>lls.max()-.01).sum()),"of 400")
import sys as _s; _s.path.insert(0,'.')
from scripts.type_ratio import ratio, SEED, STREAM, DRAWS
res = []
for s in range(400):
    c=x[rng.choice(n,2,replace=False)]; z=((x[:,None]-c)**2).sum(2); res.append(em(np.where(z==z.min(1,keepdims=True),.9,.1),1e-6))
lab=max(res,key=lambda a:a[0])[1]; small=np.bincount(lab).argmin(); t=np.where(lab==small,1,2)
ids=(f["muni_2002"] if "muni_2002" in f else data["muni_2002"]).to_numpy()
tg=pd.read_csv("data/derived/target_2018_dev.csv").set_index("muni_2002").loc[ids]
dep=data.set_index("muni_2002").loc[ids,"departamento"].to_numpy()
w=pd.DataFrame({"d":dep,"t":t,"e":tg["hogares_emig_2008_2018"].to_numpy(),"h":tg["hogares"].to_numpy()}).pivot_table(index="d",columns="t",values=["e","h"],aggfunc="sum",fill_value=0)
E,B=w["e"].to_numpy(float),w["h"].to_numpy(float); k=len(w); g=np.random.default_rng(np.random.SeedSequence(SEED,spawn_key=(STREAM,)))
with np.errstate(all="ignore"): dr=ratio(E,B,g.integers(0,k,(DRAWS,k)))
both=(B>0).all(1); sh=E[both]/B[both]
print("ratio",round(float(ratio(E,B,np.arange(k))),2),"ci",np.nanquantile(dr,[.025,.975]).round(2),"both",int(both.sum()),"higher",int((sh[:,1]>sh[:,0]).sum()),"nan",int(np.isnan(dr).sum()), "inf", int(np.isinf(dr).sum()))
prof=pd.DataFrame(x,columns=INPUTS).groupby(t).mean().T.round(2); print(prof.to_string())
