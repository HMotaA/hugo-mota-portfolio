"""Fidelity: own (c) vs mgcv, (d) vs scikit-learn, (e) likelihood vs scikit-learn, on simulated data."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import plain_errors  # noqa: F401 - a missing file gives one plain line
import proc as P, world as W, numpy as np, time, warnings, subprocess, tempfile, os
warnings.filterwarnings('ignore')
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.gaussian_process import GaussianProcessRegressor
from sklearn.gaussian_process.kernels import RBF, ConstantKernel, WhiteKernel
v=W.World(1.,'line',1.)
for sd in (3,4):
    d=v.draw(np.random.default_rng(sd)); k,n=d['k'].astype(float),d['n'].astype(float); XX=np.column_stack([d['X'],d['z']]); y=k/n
    for m in 'cdef':
        t=time.time(); o=P.predict(d['z'],d['X'],d['dep'],d['dep'],k,n,m); print(m,round(100*abs(o[m]-y).mean(),4),'sec',round(time.time()-t,2))
    # (d) study tuning for one fold in sklearn
    dep=d['dep']; g=6; tr=dep!=g; two=lambda x,k,n:(np.vstack([x,x]),np.r_[np.ones(len(x)),np.zeros(len(x))],np.r_[k,n-k])
    cnt=np.arange(50,601,50); dev={q:np.zeros(len(cnt)) for q in (2,3)}
    for h in range(18):
        if h==g: continue
        inn=tr&(dep!=h); out=dep==h; xs,ys,ws=two(XX[inn],k[inn],n[inn])
        for q in (2,3):
            m=GradientBoostingClassifier(learning_rate=.05,max_depth=q,n_estimators=600,min_samples_leaf=40,random_state=0).fit(xs,ys,sample_weight=ws)
            for j,p in enumerate(m.staged_predict_proba(XX[out])):
                if (j+1)%50==0: r=p[:,1]; dev[q][(j+1)//50-1]+=-2*np.sum(k[out]*np.log(r)+(n[out]-k[out])*np.log(1-r))
    b={q:next((i for i in range(len(cnt)-1) if dev[q][i+1]>=dev[q][i]),len(cnt)-1) for q in (2,3)}; q=min((2,3),key=lambda q:dev[q][b[q]]); T=int(cnt[b[q]])
    xs,ys,ws=two(XX[tr],k[tr],n[tr]); m=GradientBoostingClassifier(learning_rate=.05,max_depth=q,n_estimators=T,min_samples_leaf=40,random_state=0).fit(xs,ys,sample_weight=ws); ps=m.predict_proba(XX[~tr])[:,1]
    xf=np.ascontiguousarray(XX.astype(np.float32).astype(float).T).ravel(); so=np.argsort(XX,axis=0,kind='stable').T.astype(np.int32).copy(order='C').ravel(); F=np.zeros(266); inf=np.zeros(2,np.int32)
    P.L.fit_tuned(266,12,xf,so,k,n,dep.astype(np.int32),18,g,F,inf); print('GBM sklearn',q,T,'own',inf,'max diff points',100*abs(P.expit(F[~tr])-ps).max())
    # (e)
    S=(XX-XX[tr].mean(0))/XX[tr].std(0); yl=P.elogit(k,n); av=1/(k+.5)+1/(n-k+.5)
    gp=GaussianProcessRegressor(ConstantKernel(1.)*RBF(np.ones(12),(.01,1000.))+WhiteKernel(.1,(1e-6,10.)),alpha=av[tr]/np.var(yl[tr]),normalize_y=True,n_restarts_optimizer=10,random_state=1).fit(S[tr],yl[tr])
    S0=(XX-XX.mean(0))/XX.std(0); w0=P.gp(S0,yl,av,S0,ret=True); f1,l1=P.gp(S[tr],yl[tr],av[tr],S[~tr],(w0,)); f2,l2=P.gp(S[tr],yl[tr],av[tr],S[~tr])
    print('GP lml sklearn',gp.log_marginal_likelihood_value_,'own warm',l1,'own 2 starts',l2,'max diff pts',100*abs(P.expit(f1)-P.expit(gp.predict(S[~tr]))).max())
    # (c)
    A=np.column_stack([np.ones(266),S]); b,_,a1,a2,_=P.glmm(A[tr],dep[tr],k[tr],n[tr])
    with tempfile.TemporaryDirectory(dir='.') as t:
        np.savetxt(t+'/x.csv',np.column_stack([k,n-k,dep,S])[tr],delimiter=',')
        r=subprocess.run(['Rscript','-e',f'library(mgcv);d<-read.csv("{t}/x.csv",header=F);names(d)<-c("k","m","dep",paste0("x",1:12));d$dep<-factor(d$dep);d$mu<-factor(1:nrow(d));f<-gam(as.formula(paste("cbind(k,m)~",paste0("x",1:12,collapse="+"),"+s(dep,bs=\'re\')+s(mu,bs=\'re\')")),family=binomial,data=d,method="REML");cat(coef(f)[1:13],gam.vcomp(f)[1:2,1])'],capture_output=True,text=True)
    c=np.array([float(x) for x in r.stdout.split()[-15:]]); print('GLMM max coef diff',abs(c[:13]-b).max(),'SDs mgcv',c[13:],'own',a1,a2)
