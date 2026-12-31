# Written by the cold auditor (another Claude agent), 2026-12-31. Changed here: only these lines and, in mysim.py, the path of the project.
# Independent program: own simulator, own PQL, own REML, own Satterthwaite. Takes only the frame and the theme terms from the study.
import sys; from pathlib import Path; sys.path.insert(0,str(Path(__file__).resolve().parents[2])); import plain_errors
import sys,os,time,numpy as np,pandas as pd
from pathlib import Path
from multiprocessing import Pool
from scipy import stats
from scipy.linalg import cho_factor,cho_solve
from scipy.optimize import minimize
R=Path(__file__).resolve().parents[4]; sys.path.insert(0,str(R))
from src.part2 import EARLIER,NODES,model_frame,theme_terms
from src.themes import load_config
G={}
def setup():
    d=R/'data/derived'; geo=pd.read_csv(d/'geo_2002.csv'); f=model_frame(pd.read_csv(d/'dataset_dev.csv'),geo,load_config(R/'config/themes.json'))
    n=len(f); code=pd.factorize(f.departamento)[0]; Z=np.eye(code.max()+1)[code]
    e=pd.read_csv(d/'vecinos_knn5_dev.csv'); e=e[e.km<=100]; pos={m:i for i,m in enumerate(f.muni_2002)}
    A=np.zeros((n,n)); 
    for a,b in zip(e.muni_a,e.muni_b): A[pos[a],pos[b]]=A[pos[b],pos[a]]=1
    K=np.linalg.pinv(np.diag(A.sum(1))-A,hermitian=True)
    def scale(K):  # mean within-department variance = 1
        tot=0
        for g in range(Z.shape[1]):
            i=np.flatnonzero(code==g); B=K[np.ix_(i,i)]; tot+=len(i)*(np.trace(B)-B.sum()/len(i))/(len(i)-1)
        return K/(tot/n)
    K=scale(K)
    c=np.radians(geo.set_index('muni_2002').loc[f.muni_2002,['lat','lon']].to_numpy(float))
    u=np.c_[np.cos(c[:,0])*np.cos(c[:,1]),np.cos(c[:,0])*np.sin(c[:,1]),np.sin(c[:,0])]; km=6371*np.arccos(np.clip(u@u.T,-1,1)); np.fill_diagonal(km,0)
    draw={'icar':K,'exp50':scale(np.exp(-km/50)),'exp150':scale(np.exp(-km/150))}
    root={}
    for k,v in draw.items():
        w,q=np.linalg.eigh(v); root[k]=q*np.sqrt(np.maximum(w,0))
    conds=[(t,c) for t,o in NODES.items() for c in o]
    X={t:np.c_[np.ones(n),f[theme_terms(t,[])].to_numpy(float)] for t in NODES}
    bet={t:Z.shape[1]-sum(all(np.ptp(x[code==g,j])<1e-9 for g in range(Z.shape[1])) for j in range(x.shape[1])) for t,x in X.items()}
    G.update(f=f,n=f.n.to_numpy(float),y=f.y.to_numpy(float),Z=Z,code=code,K=K,root=root,conds=conds,X=X,bet=bet,ZZ=Z@Z.T)
    G['mu']=np.log(G['y'].sum()/G['n'].sum())
def reml(z,v,X,Ks,start):
    def parts(t):
        V=np.diag(v)+sum(np.exp(2*a)*k for a,k in zip(t,Ks)); c=cho_factor(V,lower=True,check_finite=False); Vi=cho_solve(c,np.eye(len(z)),check_finite=False)
        ViX=Vi@X; C=np.linalg.inv(X.T@ViX); P=Vi-ViX@C@ViX.T; Pz=P@z
        return 2*np.log(np.diag(c[0])).sum()-np.linalg.slogdet(C)[1]+z@Pz,P,Pz,C,ViX
    def obj(t):
        val,P,Pz,_,_=parts(t); return val,np.array([2*np.exp(2*a)*(np.vdot(P,k)-Pz@k@Pz) for a,k in zip(t,Ks)])
    lo,hi=np.log(.01),np.log(5); r=minimize(obj,np.log(start),jac=True,method='L-BFGS-B',bounds=[(lo,hi)]*len(Ks),options=dict(gtol=1e-2,ftol=1e-10))
    val,P,Pz,C,ViX=parts(r.x); return r.x,C@(ViX.T@z),C,P,ViX@C
def analyse(y):
    n,out=G['n'],{}; I=np.eye(len(y)); est,se,df=[],[],[]
    work={}
    for t,c in G['conds']:
        X=G['X'][t]
        if t not in work:
            p=(y+.5)/(n+1); eta=np.log(p/(1-p)); s=np.array([.55,.8])
            for _ in range(12):   # PQL to convergence, intercept by department plus independent municipality
                mu=1/(1+np.exp(-eta)); w=n*mu*(1-mu); z=eta+(y-n*mu)/w
                th,b,C,P,_=reml(z,1/w,X,[G['ZZ'],I],s); s=np.exp(th)
                new=z-(P@z)/w; ch=np.abs(new-eta).max(); eta=new
                if ch<1e-3: break
            mu=1/(1+np.exp(-eta)); w=n*mu*(1-mu); work[t]=(eta+(y-n*mu)/w,1/w)
        z,v=work[t]; Ks=[I,G['ZZ'],G['K']]; st=[.5,.5,.5]
        j=1+theme_terms(t,[]).index(c)
        if c!=EARLIER: D=G['Z']*G['f'][c].to_numpy(float)[:,None]; Ks=Ks+[D@D.T]; st=st+[.2]
        th,b,C,P,pull=reml(z,v,X,Ks,st)
        use=[i for i in range(len(Ks)) if np.exp(th[i])>.02]; PK=[P@Ks[i] for i in use]
        J=np.array([[.5*np.sum(a*q.T) for q in PK] for a in PK]); a=pull[:,j]; g=np.array([a@Ks[i]@a for i in use])
        est.append(b[j]);se.append(C[j,j]**.5);df.append(min(G['bet'][t],2*C[j,j]**2/(g@np.linalg.solve(J,g))))
    return np.array(est),np.array(se),np.array(df)
def one(job):
    world,spread,k=job; rng=np.random.default_rng([777,{'icar':1,'exp50':2,'exp150':3}[world],int(spread*1000),k]); f=G['f']
    m=G['Z'].shape[1]; eta=G['mu']+.55*rng.normal(size=m)[G['code']]+.76*G['root'][world]@rng.normal(size=len(f))
    for _,c in G['conds']:
        if c!=EARLIER: eta=eta+spread/np.sqrt(3)*rng.standard_t(3,size=m)[G['code']]*f[c].to_numpy(float)
    y=rng.binomial(G['n'].astype(int),1/(1+np.exp(-eta))).astype(float)
    try: return (world,)+analyse(y)
    except Exception as e: return (world,repr(e))
def summary(res):
    names=[c for _,c in G['conds']]
    for w in ('icar','exp150'):
        r=[x for x in res if x[0]==w and len(x)==4]; bad=sum(x[0]==w and len(x)==2 for x in res)
        if not r: continue
        p=np.array([2*stats.t.sf(abs(a/b),d) for _,a,b,d in r]); h=(p.min(1)<=.05/12); ci=stats.binomtest(int(h.sum()),len(h)).proportion_ci(method='wilson')
        print(w,'datasets',len(r),'errors',bad,'any false after Holm %.2f%% (%.1f-%.1f)'%(100*h.mean(),100*ci.low,100*ci.high),'mean single rejection %.2f'%(100*(p<=.05).mean()),{c:round(100*x,1) for c,x in zip(names,(p<=.05).mean(0))},flush=True)
if __name__=='__main__':
    setup(); t=time.time(); e,s,d=analyse(G['y']); print('real, seconds',time.time()-t)
    for (_,c),a,b,q in zip(G['conds'],e,s,d): print(c,round(a,3),round(b,4),round(q,1))
    if len(sys.argv)>1:
        limit=float(sys.argv[1]); t=time.time(); res=[]
        jobs=[(w,.17,k) for k in range(3000) for w in ('icar','exp150')]
        with Pool(6,setup) as pool:
            for r in pool.imap_unordered(one,jobs):
                res.append(r)
                if len(res)%200==0: summary(res)
                if time.time()-t>limit: pool.terminate(); break
        summary(res); import pickle; pickle.dump(res,open('mysim.pkl','wb'))
