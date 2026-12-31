"""Replica's own version of the study's procedure."""
import os
for v in ("OMP_NUM_THREADS","OPENBLAS_NUM_THREADS","MKL_NUM_THREADS","VECLIB_MAXIMUM_THREADS"): os.environ[v]="1"
import ctypes, numpy as np
from scipy.linalg import cho_factor, cho_solve, lapack
from scipy.optimize import minimize
from scipy.special import expit
L=ctypes.CDLL(os.path.join(os.path.dirname(os.path.abspath(__file__)),'libgbm.dylib'))
_d=np.ctypeslib.ndpointer(np.float64,flags='C'); _i=np.ctypeslib.ndpointer(np.int32,flags='C'); I=ctypes.c_int
L.fit_tuned.argtypes=[I,I,_d,_i,_d,_d,_i,I,I,_d,_i]; L.fit_tuned.restype=None
L.fit_fixed.argtypes=[I,I,_d,_i,_d,_d,_i,I,I,_d]; L.fit_fixed.restype=None
elogit=lambda k,n: np.log((k+.5)/(n-k+.5))

def glm(A,k,n):
    b=np.zeros(A.shape[1]); b[0]=np.log(k.sum()/(n.sum()-k.sum()))
    for _ in range(50):
        p=expit(A@b); w=n*p*(1-p); s=np.linalg.solve(A.T@(A*w[:,None]),A.T@(k-n*p)); b=b+s
        if abs(s).max()<1e-10: break
    return b

def glmm(A,dep,k,n):
    """Binomial, department and municipality Gaussian effects, Laplace REML. Returns fixed part, department effects, SDs."""
    u,g=np.unique(dep,return_inverse=True); q=len(u); p=A.shape[1]; N=len(k)
    C=np.hstack([A,np.eye(q)[g]]); st={'eta':elogit(k,n)}
    def crit(th,full=False):
        sd,sm=np.exp(th); P=np.r_[np.zeros(p),np.full(q,1/sd**2)]; eta=st['eta']; old=None
        for it in range(60):
            pr=expit(eta); W=np.maximum(n*pr*(1-pr),1e-10); yw=eta+(k-n*pr)/W; ws=1/(1/W+sm*sm)
            Sg=C.T@(C*ws[:,None]); Sg[np.diag_indices(p+q)]+=P
            cf=cho_factor(Sg,lower=True); b=cho_solve(cf,C.T@(ws*yw)); fx=C@b; v=sm*sm*ws*(yw-fx); new=fx+v
            d=abs(new-eta).max(); eta=eta+(new-eta)*min(1,3/max(d,1e-12))
            if d<1e-7: break
        st['eta']=eta; pr=expit(eta); W=n*pr*(1-pr); ws=1/(1/W+sm*sm)
        Sg=C.T@(C*ws[:,None]); Sg[np.diag_indices(p+q)]+=P; cf=np.linalg.cholesky(Sg)
        ll=(k*eta-n*np.logaddexp(0,eta)).sum()-.5*(b[p:]**2).sum()/sd**2-.5*(v**2).sum()/sm**2
        r=-(ll-q*th[0]-N*th[1]-.5*np.log(W+1/sm**2).sum()-np.log(np.diag(cf)).sum())
        return (r,b,sd,sm) if full else r
    best=None
    for s0 in ([-.5,-.2],[-2.5,-.2]):
        o=minimize(crit,s0,method='L-BFGS-B',bounds=[(-6,2),(-4,2)],options=dict(ftol=1e-10))
        if best is None or o.fun<best.fun: best=o
    _,b,sd,sm=crit(best.x,True)
    return b[:p],dict(zip(u.tolist(),b[p:])),sd,sm,best.fun

def gp_lml(th,X,X2,y,al):
    c=np.exp(th[0]); il=np.exp(-2*th[1:-1]); s=np.exp(th[-1]); N=len(y)
    Z=X*np.sqrt(il); q=(Z*Z).sum(1); R=c*np.exp(-.5*np.maximum(q[:,None]+q-2*Z@Z.T,0)); K=R.copy(); K[np.diag_indices(N)]=c+s+al
    Lc,info=lapack.dpotrf(K,lower=1)
    if info: return 1e25,np.zeros_like(th)
    ld=np.log(np.diag(Lc)).sum(); a=lapack.dpotrs(Lc,y,lower=1)[0]
    Ki=lapack.dpotri(Lc,lower=1)[0]; Ki=np.tril(Ki)+np.tril(Ki,-1).T
    M=np.outer(a,a)-Ki; tr=np.trace(M); A=M*R; np.fill_diagonal(A,np.diag(M)*c)
    gl=il*((A.sum(1)@X2)-np.einsum('ij,ij->j',X,A@X))
    return .5*y@a+ld+.5*N*np.log(2*np.pi), -np.r_[.5*A.sum(),gl,.5*s*tr]

STARTS=(0.,1.5)
def gp(X,y0,al0,Xt,starts=STARTS,ret=False):
    m,s=y0.mean(),y0.std(); y=(y0-m)/s; al=al0/np.var(y0); X2=X*X; p=X.shape[1]
    lb=[(np.log(1e-5),np.log(1e5))]+[(np.log(.01),np.log(1000))]*p+[(np.log(1e-6),np.log(10))]; best=None
    for l0 in starts:
        o=minimize(gp_lml,np.r_[0,np.full(p,l0),np.log(.1)] if np.ndim(l0)==0 else l0,args=(X,X2,y,al),jac=True,method='L-BFGS-B',bounds=lb,options=dict(maxiter=300,ftol=1e-7,gtol=1e-3))
        if best is None or o.fun<best.fun: best=o
    if ret: return best.x
    th=best.x; c=np.exp(th[0]); il=np.exp(-th[1:-1])
    def Kf(A,B): A,B=A*il,B*il; return c*np.exp(-.5*np.maximum((A*A).sum(1)[:,None]+(B*B).sum(1)-2*A@B.T,0))
    K=Kf(X,X)+np.diag(np.exp(th[-1])+al)
    return m+s*(Kf(Xt,X)@np.linalg.solve(K,y)),-best.fun

def predict(z,X,dep,fold,k,n,models='abcdef'):
    """Out-of-fold predicted shares. X: conditions, z: earlier emigration (known per municipality)."""
    k=k.astype(float); n=n.astype(float); N=len(k); XX=np.column_stack([X,z]); G=int(fold.max())+1; out={}; note=[]
    fold=fold.astype(np.int32)
    for m in models: out[m]=np.zeros(N)
    if 'c' in models: out['cu']=np.zeros(N)
    if 'd' in models:
        xf=np.ascontiguousarray(XX.astype(np.float32).astype(float).T).ravel(); so=np.argsort(XX,axis=0,kind='stable').T.astype(np.int32).copy(order='C').ravel()
    y=elogit(k,n); av=1/(k+.5)+1/(n-k+.5)
    S0=(XX-XX.mean(0))/XX.std(0); A0=np.column_stack([np.ones(N),z])   # starting points for the fold searches: the optimum on all rows
    if 'e' in models: we=(gp(S0,y,av,S0,ret=True),)
    if 'f' in models: wf=(gp(S0[:,:-1],y-A0@np.linalg.lstsq(A0,y,rcond=None)[0],av,S0,ret=True),)
    for g in range(G):
        te=fold==g; tr=~te
        if 'a' in models: out['a'][te]=k[tr].sum()/n[tr].sum()
        A=np.column_stack([np.ones(N),z]); 
        if 'b' in models: out['b'][te]=expit(A[te]@glm(A[tr],k[tr],n[tr]))
        S=(XX-XX[tr].mean(0))/XX[tr].std(0)
        if 'c' in models:
            B=np.column_stack([np.ones(N),S]); b,ue,sd,sm,_=glmm(B[tr],dep[tr],k[tr],n[tr]); e=B[te]@b
            out['c'][te]=expit(e); out['cu'][te]=expit(e+np.array([ue.get(int(h),0.) for h in dep[te]])); note.append((sd,sm))
        if 'd' in models:
            F=np.zeros(N); inf=np.zeros(2,np.int32); L.fit_tuned(N,XX.shape[1],xf,so,k,n,fold,G,g,F,inf); out['d'][te]=expit(F[te])
        if 'e' in models: out['e'][te]=expit(gp(S[tr],y[tr],av[tr],S[te],we)[0])
        if 'f' in models:
            co=np.linalg.lstsq(A[tr],y[tr],rcond=None)[0]
            out['f'][te]=expit(A[te]@co+gp(S[tr][:,:-1],y[tr]-A[tr]@co,av[tr],S[te][:,:-1],wf)[0])
    return out

def verdict(out,k,n,cl,rng,B=2000,extra=None):
    """Gain over (b), 95% percentile interval by cluster, for every model."""
    ob=k/n; err={m:100*abs(p-ob) for m,p in out.items()}; 
    if extra: err.update(extra)
    u,g=np.unique(cl,return_inverse=True); C=len(u); W=rng.multinomial(C,np.full(C,1/C),size=B); cn=np.bincount(g); den=W@cn; r={}
    for m in err:
        if m=='b': continue
        d=err['b']-err[m]; bt=W@np.bincount(g,d)/den; lo,hi=np.quantile(bt,[.025,.975]); r[m]=(float(d.mean()),float(lo),float(hi))
    return r,{m:float(e.mean()) for m,e in err.items()},{m:float(np.average(e,weights=n)) for m,e in err.items()}
