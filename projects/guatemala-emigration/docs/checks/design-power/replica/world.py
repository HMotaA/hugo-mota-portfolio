"""Replica's own data generator."""
import json, os, numpy as np
from scipy.special import expit
from scipy.optimize import brentq, fsolve
Q=json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'moments.json')))
SZ=np.array(Q['sizes']); ZD=np.array(Q['z']); DEP=np.repeat(np.arange(18),SZ); SB=np.array(Q['Sb']); SW=np.array(Q['Sw']); LM,LS=Q['logn_mean'],Q['logn_sd']
BETA,SD0,SM0=.717,.688,.845; RATE,SHARE=.0383,.0529
az=SB[0,1:]/SB[0,0]; SBZ=SB[1:,1:]-np.outer(az,SB[0,1:]); CB=np.linalg.cholesky(SBZ+1e-9*np.eye(11)); CW=np.linalg.cholesky(SW)

class World:
    """kind: 'line', 'prod' (two indexes), 'pair' (two single conditions). amp: scale of f in log-odds."""
    def __init__(s,factor,kind='line',gain=0.,M=600000,pair=None):
        s.fac,s.kind,s.gain,s.pair=factor,kind,gain,pair; r=np.random.default_rng(99)
        s.sd,s.sm=SD0*factor,SM0*factor; s.zi=r.choice(18,M,p=SZ/SZ.sum()); s.e=r.standard_normal((6,M)); s.un=r.standard_normal(M)
        if kind=='pair':
            i,j=pair; ix=[i,j]; s.b=SBZ[np.ix_(ix,ix)]; s.w=SW[np.ix_(ix,ix)]
        s.k=-.3; s.mu=-3.3; s.amp=0.; s.solve_level()
        if gain>0:
            hi=s.maxamp()*.999; s.ceiling=s.truth(hi)
            if s.ceiling<gain: raise ValueError(f'unreachable: ceiling {s.ceiling:.2f}')
            s.amp=brentq(lambda a:s.truth(a)-gain,1e-3,hi,xtol=1e-3); s.truth(s.amp)
    def shares(s):                       # variance of f at amp 1: between departments, within
        sr2=s.sm**2-(s.k*LS)**2; rho=s.sd**2/(s.sd**2+sr2)
        if s.kind=='line': return rho,1-rho
        if s.kind=='prod': return rho,1-rho   # each index has department share sqrt(rho), so the product has share rho
        vb=s.b[0,0]*s.b[1,1]+s.b[0,1]**2; t=s.b+s.w; return vb,t[0,0]*t[1,1]+t[0,1]**2-vb
    def left(s):
        vb,vw=s.shares(); return s.sd**2-s.amp**2*vb, s.sm**2-(s.k*LS)**2-s.amp**2*vw
    def maxamp(s): vb,vw=s.shares(); return min(np.sqrt(s.sd**2/vb),np.sqrt((s.sm**2-(s.k*LS)**2)/vw))
    def fpop(s):
        if s.amp==0: return 0.
        rho=s.sd**2/(s.sd**2+s.sm**2-(s.k*LS)**2); e=s.e
        if s.kind=='line': return s.amp*(np.sqrt(rho)*e[2]+np.sqrt(1-rho)*e[3])
        if s.kind=='prod': q=np.sqrt(rho); return s.amp*(np.sqrt(q)*e[2]+np.sqrt(1-q)*e[3])*(np.sqrt(q)*e[4]+np.sqrt(1-q)*e[5])
        a=np.linalg.cholesky(s.b)@e[2:4]+np.linalg.cholesky(s.w)@e[4:6]; return s.amp*(a[0]*a[1])
    def pop(s):
        lv=np.maximum(s.left(),1e-12); f=s.fpop(); ln=LM+LS*s.un
        return f,s.mu+BETA*ZD[s.zi]+f+np.sqrt(lv[0])*s.e[0]+np.sqrt(lv[1])*s.e[1]+s.k*(ln-LM),np.exp(ln)
    def solve_level(s):
        def g(t):
            s.mu,s.k=t; _,eta,n=s.pop(); p=expit(eta); return [100*((n*p).sum()/n.sum()-RATE),100*(p.mean()-SHARE)]
        s.mu,s.k=fsolve(g,[s.mu,s.k],xtol=1e-6)
    def truth(s,a):
        s.amp=a; s.solve_level(); f,eta,n=s.pop(); p=expit(eta); r=np.random.default_rng(5); y=r.binomial(np.maximum(n,50).astype(int),p)/np.maximum(n,50).astype(int)
        base=s.mu+BETA*ZD[s.zi]
        if s.kind=='line': zonly=expit(base)
        else:                              # the median of f given z is not 0: take the best constant shift
            zonly=expit(base+np.median(eta-base))
        s.known_b=100*abs(zonly-y).mean(); s.known_x=100*abs(expit(base+f)-y).mean(); s.medp=100*np.median(y)
        return s.known_b-s.known_x
    def draw(s,r):
        """One dataset: 18 real departments, 266 municipalities."""
        N=len(DEP); Xb=(CB@r.standard_normal((11,18))).T; Xw=(CW@r.standard_normal((11,N))).T; R=Xb[DEP]+Xw; X=R+az*ZD[DEP][:,None]
        lv=s.left(); f=np.zeros(N)
        if s.amp>0:
            rho=s.sd**2/(s.sd**2+s.sm**2-(s.k*LS)**2)
            if s.kind=='pair': f=s.amp*(R[:,s.pair[0]]*R[:,s.pair[1]])
            else:
                rho=np.sqrt(rho) if s.kind=='prod' else rho; w1=weights(r,rho,None); f=s.amp*(R@w1)
                if s.kind=='prod': f=f*(R@weights(r,rho,w1))
        ln=LM+LS*r.standard_normal(N); n=np.maximum(np.exp(ln),50).astype(int)
        eta=s.mu+BETA*ZD[DEP]+f+np.sqrt(max(lv[0],0))*r.standard_normal(18)[DEP]+np.sqrt(max(lv[1],0))*r.standard_normal(N)+s.k*(ln-LM)
        y=r.binomial(n,expit(eta)); base=s.mu+BETA*ZD[DEP]
        return dict(z=ZD[DEP],X=X,dep=DEP,k=y,n=n,oracle_z=expit(base),oracle_x=expit(base+f))

def weights(r,rho,w1):
    """Random direction with total variance 1 and department share rho; unrelated to w1 at both levels if given."""
    B=np.eye(11)
    if w1 is not None: B=np.linalg.svd(np.vstack([SBZ@w1,SW@w1]))[2][2:].T
    D=(1-rho)*SBZ-rho*SW; T=SBZ+SW
    for _ in range(1000):
        a,b=B@r.standard_normal(B.shape[1]),B@r.standard_normal(B.shape[1]); a/=np.sqrt(a@T@a); b/=np.sqrt(b@T@b)
        c=[b@D@b,2*a@D@b,a@D@a]; di=c[1]**2-4*c[0]*c[2]
        if di>0:
            w=a+b*((-c[1]+r.choice([-1,1])*np.sqrt(di))/(2*c[0])); return w/np.sqrt(w@T@w)
    raise RuntimeError
