"""Compare with the first program's published shares. Run: python compare.py."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import plain_errors  # noqa: F401 - a missing file gives one plain line
import json,glob,numpy as np
from read import wil,ok,S
from math import sqrt
def newc(x1,n1,x2,n2):
    p,q=x1/n1,x2/n2;a,b=wil(x1,n1);c,d=wil(x2,n2);return 100*(p-q),100*(p-q-sqrt((p-a)**2+(d-q)**2)),100*(p-q+sqrt((b-p)**2+(q-c)**2))
th={'line:0':(10,400),'line:0.5':(148,400),'line:1':(328,400),'line:1.5':(392,400),'prod:1':(29,150),'rand:0':(87,200)}
print('\n==== any of five: mine minus colleague, points, Newcombe 95%')
for w in 'AB':
    for c,(x,n) in th.items():
        D=S[(w,c)]; m=sum(any(ok(d['v'][k]) for k in 'acdef') for d in D.values()); r=newc(m,len(D),x,n); print(w,c,'%.1f vs %.1f: %+.1f (%.1f to %.1f)'%(100*m/len(D),100*x/n,*r),'agree' if r[1]<=0<=r[2] else 'DIFFER')
A={}
for f in glob.glob('abl?.jsonl'):
    for l in open(f): j=json.loads(l); A.setdefault(j['c'],{})[j['i']]=j
print('\n==== one change at a time, World B, gain 1 (paired with the frozen run)')
for c in sorted(A):
    b=S[('B','prod:1' if 'prod' in c else 'line:1')]; I=sorted(A[c]); 
    for nm,D in (('base',b),(c,A[c])):
        any5=[any(ok(D[i]['v'][k]) for k in 'acdef') for i in I]; print('%-12s n %d any %.1f%% |'%(nm,len(I),100*np.mean(any5)),' '.join('%s %.0f%% %+.2f'%(k,100*np.mean([ok(D[i]['v'][k]) for i in I]),np.mean([D[i]['v'][k][0] for i in I])) for k in 'cdef'))
    a0=np.array([any(ok(b[i]['v'][k]) for k in 'acdef') for i in I],float); a1=np.array([any(ok(A[c][i]['v'][k]) for k in 'acdef') for i in I],float); q=a1-a0; g=[A[c][i]['v']['d'][0]-b[i]['v']['d'][0] for i in I]; print('     change in any: %+.1f ± %.1f (1 s.e.); boosting gain %+.2f ± %.2f'%(100*q.mean(),100*q.std()/len(I)**.5,np.mean(g),np.std(g)/len(I)**.5))
